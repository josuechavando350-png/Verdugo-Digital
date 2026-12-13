"""Metric surface mesh and local image-coordinate tiles of the visible labels."""
import numpy as np
from .geometry import read,write

def mesh(out):
    import mfem.ser as mf
    import trimesh
    src=trimesh.load_mesh(out/'ground.glb',process=False)
    model=mf.Mesh(2,len(src.vertices),len(src.faces),0,2)
    for x,_,z in src.vertices:
        model.AddVertex(float(x),float(-z))
    for i,j,k in src.faces:
        model.AddTriangle(int(i),int(j),int(k))
    model.FinalizeTriMesh(1,0,True)
    model.UniformRefinement()
    model.Print(str(out/'ground.mesh'),12)
    check=mf.Mesh(str(out/'ground.mesh'),1,1)
    a=sum(check.GetElementVolume(i) for i in range(check.GetNE()))
    if abs(a-read(out,'geometry.json')['ground']['free_m2'])>.002 or check.GetNE()!=4*len(src.faces):
        raise ValueError('Pérdida de superficie')
    return dict(elements=check.GetNE(),area_m2=round(a,5))

def tiles(out):
    import cv2
    from pmtiles.writer import Writer
    from pmtiles.reader import Reader,MemorySource
    from pmtiles.tile import Compression,TileType,zxy_to_tileid
    labels=cv2.imread(str(out/'masks/projected.png'),cv2.IMREAD_GRAYSCALE)
    h,w=labels.shape
    size=256
    level=max(0,int(np.ceil(np.log2(max(h,w)/size))))
    side=size<<level
    padded=np.zeros((side,side),np.uint8)
    padded[:h,:w]=labels
    data={}
    for z in range(level+1):
        n=size<<z
        grid=cv2.resize(padded,(n,n),interpolation=cv2.INTER_NEAREST)
        for y in range(1<<z):
            for x in range(1<<z):
                tile=grid[y*size:(y+1)*size,x*size:(x+1)*size]
                if np.any(tile):
                    data[zxy_to_tileid(z,x,y)]=cv2.imencode('.png',tile)[1].tobytes()
    path=out/'labels.pmtiles'
    with path.open('wb') as f:
        writer=Writer(f)
        for k,v in sorted(data.items()):
            writer.write_tile(k,v)
        writer.finalize(dict(tile_compression=Compression.NONE,tile_type=TileType.PNG),
                        dict(name='Local image labels',pixel_width=w,pixel_height=h,geographic=False))
    archive=Reader(MemorySource(path.read_bytes()))
    canvas=np.zeros_like(padded)
    for y in range(1<<level):
        for x in range(1<<level):
            buf=archive.get(level,x,y)
            if buf:
                canvas[y*size:(y+1)*size,x*size:(x+1)*size]=cv2.imdecode(np.frombuffer(buf,'uint8'),0)
    if not np.array_equal(padded,canvas):
        raise ValueError('Pérdida en el mosaico')
    return dict(tiles=len(data),maxzoom=level,geographic=False)

def build(base,out):
    return write(out,'surface.json',dict(mesh=mesh(out),labels=tiles(out),ground=verify_ground(base,out)))


def verify_ground(base,out):
    import open3d as o3
    import trimesh
    from manifold3d import CrossSection
    from pint import UnitRegistry
    shape=trimesh.load_mesh(out/'ground.glb',process=False)
    floor=o3.geometry.TriangleMesh(o3.utility.Vector3dVector(np.array(shape.vertices,copy=True)),
                                  o3.utility.Vector3iVector(np.array(shape.faces,copy=True)))
    surface=floor.get_surface_area()
    site=read(base,'site.json')
    cut=CrossSection([np.asarray(site['terreno']['poligono'],float)])
    for u in [*site['condos'],*site['alberca'],site['lobby'],site['amenidades']]:
        x,X=u['x']
        y,Y=u['y']
        y=u.get('terraza_desde',y)
        cut=cut-CrossSection([np.asarray([[x,y],[X,y],[X,Y],[x,Y]],float)])
    length=UnitRegistry().Quantity(15,'cm').to('meter').magnitude
    layer=cut.extrude(length)
    if not floor.is_edge_manifold() or abs(layer.volume()/length-surface)>.1:
        raise ValueError('La plataforma de prueba difiere del suelo')
    return dict(area_m2=surface,example_thickness_m=length,example_volume_m3=layer.volume())
