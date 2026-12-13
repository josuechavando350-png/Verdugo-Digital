"""Render a synthetic calibration target in a standalone Blender process."""
import bpy
import math
from mathutils import Vector
from pathlib import Path
import sys

folder, source, height, *light = sys.argv[sys.argv.index('--')+1:]
h = float(height)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.shading_system = True
scene.cycles.device = 'CPU'
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.resolution_x = scene.render.resolution_y = 512
scene.world = bpy.data.worlds.new('Estudio')
scene.world.color = (.65, .57, .5)
scene.render.filepath = str(Path(folder)/'foto.png')


def clay(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.)
    bsdf.inputs['Roughness'].default_value = .39
    return m


red = clay('Oaxaca', (.30, .073, .023))
gold = clay('Metal', (.55, .32, .15))
tree = gold.node_tree
metal = tree.nodes.new('ShaderNodeScript')
code = bpy.data.texts.new('studio.osl')
formula = Path(source).read_text().split('Ci = ')[1].split(';')[0]
code.write('shader studio(float Ks=1, float eta=10, color Cs=color(.95,.52,.17), output closure color Result=0){ Result = '+formula+'; }')
metal.mode = 'INTERNAL'
metal.script = code
metal.update()
tree.links.new(metal.outputs['Result'], tree.nodes.get('Material Output').inputs['Surface'])
path = [(.17,0),(.19,.01),(.19,.045),(.18,.06),(.21,.09)]
for i in range(51):
    t = i/50
    path.append((.21+.175*math.sin(t*math.pi)**1.08-.07*t, .095+.755*t))
path.extend([(.14,.88),(.14,.91),(.14,.925),(.14,.975),(.152,.985),(.152,1),(.125,1),(.124,.84),(.001,.79)])
v, faces = [], []
steps = 192
for j,(r,z) in enumerate(path):
    for i in range(steps):
        a = math.tau*i/steps
        radius = r+.006*math.cos(24*a) if .1 < z < .84 else r
        v.append((radius*h*math.cos(a),radius*h*math.sin(a),h*z))
        if j:
            p = (j-1)*steps
            ni = (i+1)%steps
            faces.append((p+i,p+ni,p+steps+ni,p+steps+i))
data = bpy.data.meshes.new('Pieza')
data.from_pydata(v,[],faces)
obj = bpy.data.objects.new('Pieza',data)
scene.collection.objects.link(obj)
data.materials.append(red)
data.materials.append(gold)
for f in data.polygons:
    f.use_smooth = True
    f.material_index = int(path[f.index//steps][1] in (.91,.985,.01))
bpy.ops.mesh.primitive_plane_add(size=10, location=(0,h,0), rotation=(math.pi/2,0,0))
bpy.context.object.data.materials.append(clay('Fondo', (.72,.67,.58)))
center = Vector((0,0,h*.5))
for pos, power, rgb in [((-2,-2,2.7),17,tuple(map(float,light))), ((2,.35,1.5),10,(.9,.96,1))]:
    bpy.ops.object.light_add(type='AREA',location=center+Vector(pos)*h)
    lamp = bpy.context.object
    lamp.rotation_euler = (center-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.size = 2.3*h
    lamp.data.energy = power*(h/.51)**2
    lamp.data.color = rgb
bpy.ops.object.camera_add(location=(0,-4*h,.5*h),rotation=(math.pi/2,0,0))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 1.25*h
bpy.ops.render.render(write_still=True)
