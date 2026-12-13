"""Interchange in local metres. The source model is never rewritten."""
import json
import struct
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from .setup import NATIVE,binaries

def read(folder,name):
    return json.loads((folder/name).read_bytes())

def write(folder,name,data):
    (folder/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))
    return data

def atlas(base,out):
    import pyvista as pv
    binaries()
    raw=(base/'master.glb').read_bytes()
    end=20+struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:end])
    buf=bytearray(raw[end+8:])
    attrs=[p['attributes'] for m in doc['meshes'] for p in m['primitives']]
    def extract(i):
        a=doc['accessors'][i]
        v=doc['bufferViews'][a['bufferView']]
        if a['componentType']!=5126 or a['type']!='VEC3' or 'byteStride' in v:
            raise ValueError('Se requiere el formato de estate')
        return np.frombuffer(buf,'<f4',count=a['count']*3,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
    mats=[np.hstack([extract(a['POSITION']),extract(a['NORMAL'])]) for a in attrs]
    data=np.vstack(mats)
    with tempfile.TemporaryDirectory(dir=out) as work:
        i,o=Path(work)/'in',Path(work)/'out'
        i.write_bytes(struct.pack('<I',len(data))+data.tobytes())
        stats=subprocess.check_output([NATIVE/'atlas',i,o],timeout=150).split()
        dims=list(map(int,stats))
        layout=np.fromfile(o,'<f4').reshape(len(data),6)
    u,t=layout[:,:2],layout[:,2:5]
    if (not np.isfinite(layout).all() or u.min()<0 or u.max()>1
        or abs((t*data[:,3:]).sum(axis=1)).max()>1e-4 or not np.allclose(abs(layout[:,5]),1)
        or not np.allclose(np.linalg.norm(t,axis=1),1,atol=1e-5)):
        raise ValueError('Tangentes o UV incorrectas')
    i=0
    for a,rows in zip(attrs,mats,strict=True):
        for name,values in [('TEXCOORD_0',layout[i:i+len(rows),:2]),('TANGENT',layout[i:i+len(rows),2:])]:
            a[name]=len(doc['accessors'])
            doc['accessors'].append(dict(bufferView=len(doc['bufferViews']),count=len(rows),
                                         componentType=5126,type='VEC'+str(values.shape[1])))
            doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=values.nbytes,target=34962))
            buf.extend(values.tobytes())
        i+=len(rows)
    doc['buffers'][0]['byteLength']=len(buf)
    head=json.dumps(doc,separators=(',',':')).encode()
    head+=b' '*(-len(head)%4)
    (out/'editable.glb').write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(buf),len(head),b'JSON')
        +head+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    triangles=np.arange(len(data)).reshape(-1,3)
    surface=pv.PolyData.from_regular_faces(data[:,:3].copy(),triangles)
    surface.cell_data['material']=np.repeat(np.arange(len(mats)),[len(m)//3 for m in mats])
    surface=surface.compute_cell_sizes(length=False,volume=False)
    if np.min(surface.cell_data['Area'])<=0:
        raise ValueError('Triángulos degenerados')
    surface.save(out/'inspection.vtp')
    surface.save(out/'inspection.stl')
    import trimesh
    trimesh.Trimesh(data[:,:3],triangles,process=False).export(out/'rays.ply')
    return dict(atlas=dims,vertices=len(data),triangles=len(triangles),
                mesh_area_m2=round(float(surface.cell_data['Area'].sum()),4),materials=doc['materials'])

def free_space(site,audit,out):
    import mapbox_earcut
    import trimesh
    from shapely.geometry import box,Polygon
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    parts=[box(p['x'][0],p.get('terraza_desde',p['y'][0]),p['x'][1],p['y'][1])
           for p in [*site['condos'],*site['alberca'],site['amenidades'],site['lobby']]]
    plot=Polygon(site['terreno']['poligono'])
    lines=[str(len(parts))]
    for p in [plot,*parts]:
        xy=np.rint(np.asarray(orient(p).exterior.coords[:-1])*1000).astype(int)
        lines.append(' '.join(map(str,[len(xy),*xy.flat])))
    result=subprocess.check_output([NATIVE/'plot'],input=('\n'.join(lines)+'\n').encode(),timeout=10).decode().splitlines()
    area,num=result[0].split()
    rings=[np.array(s.split()[1:],float).reshape(-1,2)/1000 for s in result[1:]]
    if len(rings)!=int(num) or not rings:
        raise ValueError('No hay suelo recortado')
    ground=Polygon()
    for r in rings:
        ground=ground.symmetric_difference(Polygon(r))
    meshes=[]
    for p in ([ground] if ground.geom_type=='Polygon' else ground.geoms):
        loops=[np.asarray(q.coords[:-1]) for q in [p.exterior,*p.interiors]]
        xy=np.vstack(loops)
        ids=mapbox_earcut.triangulate_float64(xy,np.cumsum(list(map(len,loops)),dtype='uint32'))
        meshes.append(trimesh.Trimesh(np.column_stack([xy[:,0],np.zeros(len(xy)),-xy[:,1]]),ids.reshape(-1,3)))
    floor=trimesh.util.concatenate(meshes)
    if abs(floor.area-float(area))>1e-4 or ground.symmetric_difference(plot.difference(unary_union(parts))).area>.1:
        raise ValueError('Diferencia de superficie superior a la tolerancia')
    floor.export(out/'ground.glb')
    return dict(free_m2=float(area),triangles=len(floor.faces),ratio=round(float(area)/audit['terreno_m2'],6))

def build(base,out):
    import build123d
    info=atlas(base,out)
    site=read(base,'site.json')
    floor=free_space(site,read(base,'audit.json'),out)
    solid=build123d.import_step(base/'master.step')
    solids=solid.solids()
    parts=read(base,'parts.json')
    vol=sum((p['ring'][1][0]-p['ring'][0][0])*(p['ring'][2][1]-p['ring'][1][1])*(p['z1']-p['z0']) for p in parts)
    delta=abs(sum(v.volume for v in solids)*1e-9-vol)
    if len(solids)!=len(parts) or delta>1e-4:
        raise ValueError(f'Sólidos STEP discordantes {len(solids)}, delta {delta}')
    return write(out,'geometry.json',dict(**info,ground=floor,solids=len(solids),sum_volumes_m3=round(vol,5)))
