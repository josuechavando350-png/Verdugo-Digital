"""Local 2.5D terrain only. Reject gaps instead of padding the surface."""
import json
from pathlib import Path
import subprocess
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import median_filter, gaussian_filter


def footprint(model,building):
    import trimesh
    lo,hi=trimesh.load(model,force="scene").bounds
    if not np.allclose([*lo,*hi],[-building.width/2,0,-building.depth,
                 building.width/2,building.height,0],atol=.001,rtol=0):
        raise ValueError("La envolvente GLB no coincide con la escena")
    return float(hi[0]-lo[0]),float(hi[2]-lo[2])


def filter_cloud(xyz,rgb,out):
    import open3d as o3d
    cloud=o3d.geometry.PointCloud()
    cloud.points=o3d.utility.Vector3dVector(xyz)
    cloud.colors=o3d.utility.Vector3dVector(rgb.astype(float)/255)
    cloud,_=cloud.remove_statistical_outlier(nb_neighbors=12,std_ratio=2.)
    cloud=cloud.voxel_down_sample(.13)
    pts=np.asarray(cloud.points)
    if len(pts)<350:
        raise ValueError("Nube insuficiente tras el filtrado")
    _,idx=cKDTree(pts[:,:2]).query(pts[:,:2],k=7)
    good=np.abs(pts[:,2]-np.median(pts[idx,2],axis=1))<.35
    cloud=cloud.select_by_index(np.where(good)[0].tolist())
    if not o3d.io.write_point_cloud(str(out/"nube.ply"),cloud):
        raise ValueError("No se pudo guardar la nube")
    return np.asarray(cloud.points).copy()


def terrain_grid(pts,width,depth,plot=None):
    radius=np.ceil(width/2)+7
    half_y=np.ceil(depth/2)+6
    x=np.linspace(-radius,radius,round(radius*10)+1)
    y=depth/2+np.linspace(-half_y,half_y,round(half_y*10)+1)
    if plot is not None:
        lo=np.floor(np.min(plot,axis=0))-2
        hi=np.ceil(np.max(plot,axis=0))+2
        if np.prod((hi-lo)*5+1)>100000:
            raise ValueError("Terreno demasiado grande para una toma")
        x,y=[np.linspace(a,b,int((b-a)*5)+1) for a,b in zip(lo,hi)]
    X,Y=np.meshgrid(x,y)
    dist=cKDTree(pts[:,:2]).query(np.stack([X,Y],axis=-1))[0]
    if dist.max()>2.5:
        raise ValueError("Queda una zona sin observaciones a menos de 2.5 m")
    z=LinearNDInterpolator(pts[:,:2],pts[:,2])(X,Y)
    if not np.isfinite(z).all():
        raise ValueError("El levantamiento no cubre el rectángulo de trabajo")
    Z=median_filter(z,size=3)
    return np.stack([X,Y,Z],axis=-1),float(dist.max())


def raster(grid,site,dest,temp):
    # The grid is local east/north, anchored at the scenario origin, not a surveyed datum.
    if not -80<=site.lat<=84:
        raise ValueError("Origen fuera de UTM")
    epsg=(32600 if site.lat>=0 else 32700)+min(60,int((site.lon+180)//6)+1)
    ref=f"EPSG:{epsg}"
    raw=subprocess.check_output(["gdaltransform","-s_srs","EPSG:4326","-t_srs",ref],
                    input=f"{site.lon} {site.lat}\n",text=True,timeout=15)
    east,north,_=map(float,raw.split())
    h,w=grid.shape[:2]
    x0,y0=grid[0,0,:2]+[east,north]
    step=grid[0,1,0]-grid[0,0,0]
    asc=temp/"height.asc"
    with asc.open("w") as f:
        f.write(f"ncols {w}\nnrows {h}\nxllcenter {x0}\nyllcenter {y0}\ncellsize {step}\nNODATA_value -9999\n")
        np.savetxt(f,grid[::-1,:,2],fmt="%.6f")
    target=dest/"relieve.tif"
    subprocess.run(["gdal_translate","-q","-of","GTiff","-ot","Float32","-a_srs",ref,
          "-co","COMPRESS=DEFLATE",str(asc),str(target)],check=True,timeout=30)
    info=json.loads(subprocess.check_output(["gdalinfo","-json",str(target)],timeout=20))
    if info["size"]!=[w,h] or str(epsg) not in info["coordinateSystem"]["wkt"]:
        raise ValueError("Error en el GeoTIFF")
    return dict(crs=ref,anchor_utm=[east,north],size=[w,h],cell_m=round(float(step),5),
                vertical="altura local, sin datum vertical",orientation="X este, Y norte")


def facets(h,w):
    k=np.arange(h*w,dtype=np.uint32).reshape(h,w)[:-1,:-1].ravel()
    faces=np.vstack((np.stack((k,k+1,k+w+1),axis=1),np.stack((k,k+w+1,k+w),axis=1)))
    return np.ascontiguousarray(faces)


def earthwork(grid,width,depth,plot=None):
    """Closed, consistently wound terrain solid clipped by a conceptual footprint."""
    import manifold3d as mf
    h,w=grid.shape[:2]
    top=grid.reshape(-1,3)
    n=len(top)
    base=top.copy()
    base[:,2]=min(-1.,float(top[:,2].min())-1.)
    ids=np.arange(n,dtype=np.uint32).reshape(h,w)
    loop=np.r_[ids[0,:-1],ids[:-1,-1],ids[-1,:0:-1],ids[:0:-1,0]]
    nxt=np.roll(loop,-1)
    face=facets(h,w)
    tri=np.vstack([face,face[:,::-1]+n,np.stack((loop,loop+n,nxt+n),axis=1),
                   np.stack((loop,nxt+n,nxt),axis=1)]).astype('uint32')
    m=mf.Manifold(mf.Mesh(np.vstack((top,base)).astype('f'),tri))
    if m.status()!=mf.Error.NoError or m.volume()<=0:
        raise ValueError("El terreno no cierra")
    bottom=float(base[0,2])
    if plot is not None:
        from shapely import Polygon
        from shapely.geometry.polygon import orient
        footprint=Polygon(plot)
        section=mf.CrossSection(np.array(orient(footprint).exterior.coords[:-1]))
        if not footprint.is_valid or not np.isclose(section.area(),footprint.area,atol=.001):
            raise ValueError("No se pudo cerrar el lindero")
    def slab(z0,z1):
        if plot is not None:
            return section.extrude(z1-z0).translate((0,0,z0))
        return mf.Manifold.cube((width,depth,z1-z0)).translate((-width/2,0,z0))
    pad=slab(bottom,0.)
    fill=pad-m
    cut=m^slab(0,max(1.,float(top[:,2].max()+1)))
    if any(x.status()!=mf.Error.NoError for x in [fill,cut]):
        raise ValueError("Intersección no válida")
    return dict(cut_m3=round(cut.volume(),3),fill_m3=round(fill.volume(),3),level_m=0.,
                scope="Plataforma conceptual dentro del lindero CAD" if plot is not None else "Estimación conceptual bajo el rectángulo de la maqueta")


def ortho(grid,images,rec,alignment,out):
    import cv2
    cv2.setNumThreads(3)
    rot=np.array(alignment['rotation'])
    t=np.array(alignment['translation'])
    factor=alignment['metres_per_unit']
    h,w=grid.shape[:2]
    n,m=4*(h-1)+1,4*(w-1)+1
    # Supersample the measured elevations, keeping the same outer coordinates.
    x,y=np.meshgrid(np.linspace(0,w-1,m,dtype='f'),np.linspace(h-1,0,n,dtype='f'))
    z=cv2.remap(grid[:,:,2].astype('f'),x,y,cv2.INTER_LINEAR)
    xyz=np.stack([grid[0,0,0]+.2*x,grid[0,0,1]+.2*y,z],axis=-1).reshape(-1,3)
    raw=(xyz-t)@rot.T/factor
    total=np.zeros((n,m,3),'f')
    count=np.zeros((n,m),'f')
    for im in sorted(rec.images.values(),key=lambda im: im.name)[::4]:
        pic=cv2.imread(str(images/im.name))
        P=im.camera.calibration_matrix()@im.cam_from_world().matrix()
        pts=raw@P[:,:3].T+P[:,3]
        uv=(pts[:,:2]/pts[:,2:]-0.5).reshape(n,m,2).astype('f')
        a,b=uv[:,:,0],uv[:,:,1]
        valid=((a>=0)&(a<pic.shape[1]-1)&(b>=0)&(b<pic.shape[0]-1))&(pts[:,2].reshape(n,m)>0)
        weight=valid/(1+((a-pic.shape[1]/2)/240)**2+((b-pic.shape[0]/2)/180)**2)
        total+=cv2.remap(pic,a,b,cv2.INTER_LINEAR)*weight[:,:,None]
        count+=weight
    if count.min()<=0:
        raise ValueError("Vista ortogonal sin cobertura completa")
    img=np.clip(total/count[:,:,None],0,255).astype('uint8')
    if not cv2.imwrite(str(out/"ortofoto.jpg"),img,[cv2.IMWRITE_JPEG_QUALITY,94]):
        raise ValueError("No se pudo guardar la textura")
    return img


def export_mesh(grid,img,out):
    import trimesh
    h,w=grid.shape[:2]
    rgb=img[::-4,::4,::-1].copy().reshape(-1,3)
    xyz=grid.reshape(-1,3)
    world=xyz[:,[0,2,1]].copy()
    world[:,2]*=-1
    mesh=trimesh.Trimesh(vertices=world,faces=facets(h,w),vertex_colors=rgb,process=False)
    if not mesh.is_winding_consistent or mesh.face_normals[:,1].min()<=0:
        raise ValueError("Orientación no válida")
    mesh.export(out/"terreno.glb")
    check=trimesh.load(out/"terreno.glb",force="scene")
    if not np.allclose(check.bounds,mesh.bounds,atol=.001,rtol=0):
        raise ValueError("Cambió la malla durante la exportación")
    # Isotropic preview from the metric surface. Not trained radiance coefficients.
    fields="x y z nx ny nz f_dc_0 f_dc_1 f_dc_2 opacity scale_0 scale_1 scale_2 rot_0 rot_1 rot_2 rot_3".split()
    samples=np.zeros((len(world),len(fields)),dtype='<f4')
    samples[:,:3]=world
    samples[:,6:9]=(rgb/255.-.5)/.28209479177387814
    samples[:,9]=2.9
    samples[:,10:13]=np.log([.139,.062,.139])
    samples[:,13]=1
    header=["ply","format binary_little_endian 1.0","comment metric preview - no trained network",
            f"element vertex {len(world)}"]+[f"property float {k}" for k in fields]+["end_header",""]
    source=out/"muestras.ply"
    with source.open("wb") as f:
        f.write("\n".join(header).encode())
        samples.tofile(f)
    cli=Path(__file__).resolve().parent/"node_modules/.bin/splat-transform"
    subprocess.run([str(cli),"--gpu","cpu",str(source),str(out/"terreno.sog")],check=True,timeout=180)
    return dict(vertices=len(world),triangles=len(mesh.faces),surface_area_m2=round(float(mesh.area),3),
                splats=len(world),trained=False)


def refine(grid,images,rec,alignment):
    """Use the sparse surface as a depth prior for multiview forward/backward optical flow."""
    import cv2
    cv2.setNumThreads(3)
    rot=np.array(alignment['rotation'])
    t=np.array(alignment['translation'])
    factor=alignment['metres_per_unit']
    xyz=grid.reshape(-1,3)
    raw=(xyz-t)@rot.T/factor
    frames={}
    for im in rec.images.values():
        p=im.camera.calibration_matrix()@im.cam_from_world().matrix()
        projected=raw@p[:,:3].T+p[:,3]
        uv=(projected[:,:2]/projected[:,2:]-.5).astype('f')
        frames[int(Path(im.name).stem)]=(p,uv,cv2.imread(str(images/im.name),0))
    measurements=[]
    opts=dict(winSize=(13,13),maxLevel=0,flags=cv2.OPTFLOW_USE_INITIAL_FLOW,
        criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,15,.01))
    for i in sorted(frames)[::3]:
        if i+8 not in frames:
            continue
        a,start,first=frames[i]
        b,end,second=frames[i+8]
        flow,ok,err=cv2.calcOpticalFlowPyrLK(first,second,start,end.copy(),**opts)
        back,reverse,_=cv2.calcOpticalFlowPyrLK(second,first,flow,start.copy(),**opts)
        good=(ok.ravel()==1)&(reverse.ravel()==1)&(err.ravel()<18)&(np.linalg.norm(back-start,axis=1)<.45)
        hom=cv2.triangulatePoints(a,b,(start+.5).T,(flow+.5).T)
        recovered=(hom[:3]/hom[3]).T@rot*factor+t
        difference=recovered-xyz
        # Project the height correction vertically at the grid node.
        good &= np.isfinite(difference).all(axis=1)&(np.abs(difference[:,2])<.25)
        measurements.append(np.where(good,difference[:,2],np.nan))
    if len(measurements)<3:
        raise ValueError("Pocos pares de cámaras para estimar profundidad")
    values=np.stack(measurements)
    valid=np.sum(np.isfinite(values),axis=0)>=3
    if valid.mean()<.6:
        raise ValueError("Correspondencias densas insuficientes")
    refined=grid.copy()
    refined[:,:,2].reshape(-1)[valid]+=.5*np.nanmedian(values[:,valid],axis=0)
    refined[:,:,2]=gaussian_filter(refined[:,:,2],sigma=1.2)
    return refined,dict(stereo_pairs=len(measurements),refined_nodes=int(valid.sum()),coverage=float(valid.mean()))
