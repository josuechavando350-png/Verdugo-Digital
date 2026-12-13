"""Runs only in the isolated Blender process. Exterior massing at scale 1:200."""
import bpy
import json
import os
from pathlib import Path
import struct
import sys
import math
import numpy as np

base,out,tmp=map(Path,sys.argv[sys.argv.index('--')+1:])
def read(folder,name):
    return json.loads((folder/name).read_bytes())
if not bpy.app.openvdb.supported:
    raise ValueError('Se requiere la retícula de OpenVDB de Blender')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
site=read(base,'site.json')
cad=read(out,'plot.json')
field=read(out,'reference.json') if (out/'reference.json').exists() else None
gis=None
if field:
    os.environ['IMAGEIO_NO_INTERNET']='1'
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(tmp))
    from BlenderGIS.geoscene import GeoScene
    ref=read(out,'survey/quality.json')['grid']
    geo=GeoScene(scene)
    geo.crs=ref['crs']
    geo.setOriginPrj(*ref['anchor_utm'],synch=False)
    projected=[geo.view3dToProj(x,y) for x,y in cad['plot']]
    error=max(math.dist(geo.projToView3d(*q),v) for q,v in zip(projected,cad['plot']))
    if error>.001 or not geo.isGeoref:
        raise ValueError('Desfase de los linderos en BlenderGIS')
    gis=dict(synthetic=field['synthetic'],crs=geo.crs,vertices=projected,error_m=error)
    scene['source_kind']='synthetic' if field['synthetic'] else 'unverified'
    bpy.ops.import_scene.gltf(filepath=str(out/'survey/terreno.glb'))
    for obj in scene.objects:
        obj.name='Terreno de referencia'
        obj.hide_render=True
        obj.hide_set(True)
# One overlapping solid per step. The full architectural STEP is never remeshed.
verts=[];faces=[]
def prism(ring,a,b):
    m=len(verts)
    count=len(ring)
    verts.extend((x,y,z) for z in [a,b] for x,y in ring)
    faces.extend([list(range(m,m+count))[::-1],list(range(m+count,m+2*count))])
    for i in range(count):
        j=(i+1)%count
        faces.append((m+i,m+j,m+j+count,m+i+count))
def rect(r,base,top):
    (a,b),(c,d)=r['x'],r['y']
    prism([(a,c),(b,c),(b,d),(a,d)],base,top)

prism(cad['plot'],-.75,0)
step=site['altura_nivel']
for u in site['condos']:
    prism(cad['modules'][str(u['n'])],-.25,site['niveles']*step)
    for i in range(site['niveles']):
        rect(dict(x=u['x'],y=[u['terraza_desde'],u['y'][0]+.36]),i*step-.25,i*step+.23)
for r in [site['lobby'],site['amenidades']]:
    rect(r,-.25,r['altura'])
for r in site['alberca']:
    rect(r,-.25,.24)
mesh=bpy.data.meshes.new('Volumetría')
mesh.from_pydata(verts,[],faces)
mesh.update()
obj=bpy.data.objects.new('Maqueta conceptual',mesh)
scene.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
voxel=max(.14,max(max(x,y) for x,y in cad['plot'])/340)
mesh.remesh_voxel_size=voxel
mesh.use_remesh_fix_poles=False
mesh.use_remesh_preserve_volume=True
if bpy.ops.object.voxel_remesh()!={'FINISHED'}:
    raise ValueError('No se pudo consolidar la volumetría')
mesh=obj.data
mesh.calc_loop_triangles()
xyz=np.empty(len(mesh.vertices)*3,dtype='<f4')
tri=np.empty(len(mesh.loop_triangles)*3,dtype='<i4')
mesh.vertices.foreach_get('co',xyz)
mesh.loop_triangles.foreach_get('vertices',tri)
with (tmp/'surface.bin').open('wb') as stream:
    stream.write(struct.pack('<II',len(xyz)//3,len(tri)//3))
    xyz.tofile(stream)
    tri.tofile(stream)
report=dict(blender=bpy.app.version_string,openvdb=bpy.app.openvdb.version_string,voxel_m=voxel,
            gis=gis,scale=200,source='CAD',detail='Massing only')
(out/'miniature.json').write_text(json.dumps(report,indent=2))
# Keyframes over the CAD modules in local metric coordinates, converted to Y-up for glTF.
from mathutils import Matrix,Vector
axis=Matrix.Rotation(-math.pi/2,4,'X')
bpy.ops.object.camera_add()
scene.camera=cam=bpy.context.object
cam.rotation_mode='QUATERNION'
cam.data.sensor_fit='VERTICAL'
cam.data.angle=math.radians(42)
scene.render.fps=24
scene.frame_start=1
frames=[]
height=site['altura_nivel']*site['niveles']
width=site['terreno']['frente']
stops=sorted(site['condos'],key=lambda u:u['x'][0])
for k,u in enumerate(stops):
    x=sum(u['x'])/2
    front=u['terraza_desde']
    side=max(-1,min(1,(width/2-x)/width*2.8))
    dist=max(height*2.,(u['x'][1]-u['x'][0])*1.6)
    eye=Vector((x+side*dist*.34,front-dist,height*.9))
    target=Vector((x,front+1.5,height*.46))
    cam.location=eye
    cam.rotation_quaternion=(target-eye).to_track_quat('-Z','Y')
    for key in ['location','rotation_quaternion']:
        cam.keyframe_insert(key,frame=1+24*k)
    q=axis.to_quaternion() @ cam.rotation_quaternion
    frames.append(dict(n=u['n'],position=list(axis@eye),rotation=[q.x,q.y,q.z,q.w]))
scene.frame_end=1+24*max(len(stops)-1,1)
scene.frame_set(1)
(out/'keyframes.json').write_text(json.dumps(frames,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'miniature.blend'),compress=True)
