"""Blender entry point. Invoked only as an independent CLI process."""
import bpy
import sys
import json
import random
from pathlib import Path
from math import pi, sin, cos, radians, sqrt
from mathutils import Vector as V

args = sys.argv[sys.argv.index("--")+1:]
source, model, output, elevation, azimuth = args[:5]
spec = json.loads(Path(source).read_bytes())
b = spec["building"]
root = Path(__file__).resolve().parent
rng = random.Random(7346)
r = rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "16"
scene.cycles.samples = 48
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .038
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 4
scene.cycles.sample_clamp_indirect = 4
scene.cycles.use_denoising = False  # separate OIDN step
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -.15
scene.render.use_file_extension = True
scene.world = bpy.data.worlds.new("Cielo")
scene.world.use_nodes = True
world = scene.world.node_tree
env = world.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(str(root/"assets"/(spec["sky"]+"_1k.hdr")))
world.links.new(env.outputs[0],world.nodes["Background"].inputs[0])
world.nodes["Background"].inputs[1].default_value = 1.0
bpy.ops.object.light_add(type="SUN")
sun = bpy.context.object
el,az = radians(float(elevation)), radians(float(azimuth))
sun.rotation_euler = V((-cos(el)*sin(az),-cos(el)*cos(az),-sin(el))).to_track_quat("-Z","Y").to_euler()
sun.data.energy = 6.25
sun.data.color = (1,.77,.5)
sun.data.angle = .022


def material(name,color,rough=.56,metal=0,scan=None,scale=2,trans=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    shader = t.nodes["Principled BSDF"]
    for key,value in [("Base Color",(*color,1)),("Roughness",rough),
                      ("Metallic",metal),("Transmission Weight",trans)]:
        shader.inputs[key].default_value = value
    if scan:
        coords = t.nodes.new("ShaderNodeTexCoord")
        uv = t.nodes.new("ShaderNodeVectorMath")
        uv.operation = "SCALE"
        uv.inputs[3].default_value = 1/scale
        t.links.new(coords.outputs["Object"],uv.inputs[0])
        for kind in ("diff","rough","nor_gl"):
            tex = t.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(str(root/"assets"/f"{scan}_{kind}_1k.jpg"),check_existing=True)
            tex.projection = "BOX"
            tex.projection_blend = .14
            t.links.new(uv.outputs[0],tex.inputs[0])
            if kind!="diff":
                tex.image.colorspace_settings.name="Non-Color"
            if kind=="diff":
                mix=t.nodes.new("ShaderNodeMixRGB")
                mix.blend_type="MULTIPLY"
                mix.inputs[0].default_value=1
                mix.inputs[2].default_value=(*color,1)
                t.links.new(tex.outputs[0],mix.inputs[1])
                t.links.new(mix.outputs[0],shader.inputs["Base Color"])
            if kind=="rough":
                t.links.new(tex.outputs[0],shader.inputs["Roughness"])
            if kind=="nor_gl":
                normal = t.nodes.new("ShaderNodeNormalMap")
                normal.inputs[0].default_value = .33
                t.links.new(tex.outputs[0],normal.inputs[1])
                t.links.new(normal.outputs[0],shader.inputs["Normal"])
    return m


scans = spec["materials"]
mats = {
    "stucco":material("Cal",(1,.93,.82),scan=scans["stucco"],scale=2.5),
    "timber":material("Madera",(1.1,.68,.41),scan=scans["timber"],scale=3.2),
    "rock":material("Piedra",(1.3,1.19,1.1),scan=scans["rock"],scale=4),
    "glass":material("Ventana",(.55,.65,.7),.07,.16,trans=.75),
    "rail":material("Barandal",(.68,.84,.89),.055,trans=.95),
    "bronze":material("Bronce",(.145,.09,.055),.29,.69)
}
sand=material("Arena",(1,.99,.87),scan=scans["sand"],scale=5)
bpy.ops.import_scene.gltf(filepath=str(Path(model).resolve()),merge_vertices=True)


def soften(o,width=.012):
    bevel=o.modifiers.new("Bisel","BEVEL")
    bevel.width=width
    bevel.segments=3
    bevel.limit_method="ANGLE"
    bevel.harden_normals=True


for obj in list(scene.objects):
    if obj.type!="MESH":
        continue
    key=obj.name
    obj.data.materials.clear()
    obj.data.materials.append(mats[key])
    soften(obj,.019 if key=="stucco" else .006)


def mesh(name,verts,faces,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    o=bpy.data.objects.new(name,data)
    scene.collection.objects.link(o)
    data.materials.append(mat)
    return o


def block(x,y,z,w,d,h,mat,bevel=.025):
    v=[(x+i*w/2,y+j*d/2,z+k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)]
    o=mesh(mat.name,v,f,mat)
    soften(o,bevel)
    return o


def water(name,frequency,strength):
    m=material(name,(.028,.13,.14),.085,.18,trans=.18)
    t=m.node_tree
    bs=t.nodes["Principled BSDF"]
    bs.inputs["IOR"].default_value=1.333
    tex=t.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value=frequency
    tex.inputs["Detail"].default_value=3.5
    t.links.new(t.nodes.new("ShaderNodeTexCoord").outputs["Object"],tex.inputs[0])
    bump=t.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=strength
    bump.inputs["Distance"].default_value=.035
    t.links.new(tex.outputs[0],bump.inputs["Height"])
    t.links.new(bump.outputs[0],bs.inputs["Normal"])
    return m


w=b["width"]
x=w/2
block(0,0,-1.75,4000,4000,.45,water("Mar",1.7,.64))
estate=spec.get("estate")
if estate:
    # Illustrative flat surroundings. No elevation is inferred from the site plan.
    end=max(y for _,y in estate["terreno"]["poligono"])
    block(x,90,-.55,360,198,1,sand)
    # Replace the distant horizon with an inland canopy. Neither it nor the
    # beach is part of the survey or included in the CAD.
    points=[(a,b,0) for a,b in estate["terreno"]["poligono"]]
    mesh("Terreno",points,[tuple(range(len(points)))],mats["stucco"])
    pool=water("Alberca",3,.32)
    pool.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.016,.36,.39,1)
    for rect in estate["alberca"]:
        lo,hi=rect["x"]
        fy,by=rect["y"]
        block((lo+hi)/2,(fy+by)/2,.016,hi-lo,by-fy,.028,pool,.005)
    for u in estate["condos"]:
        a,c=u["x"]
        y=u["terraza_desde"]
        # Deck, planters, built-in seat cushions and strip lights for presentation only.
        block((a+c)/2,y*.49,.024,c-a-.14,y*.89,.044,mats["timber"],.009)
        for i in range(estate["niveles"]):
            z=estate["altura_nivel"]*i+(.16 if i==0 else 0)
            block(a+.75,y+.78,z+.163,.91,.75,.325,mats["timber"])
            block(a+.75,y+.78,z+.40,.94,.78,.16,mats["stucco"],.062)
            block(a+.75,y+1.09,z+.62,.94,.16,.4,mats["stucco"],.068)
            block(c-.47,y+.56,z+.23,.72,.69,.46,mats["stucco"])
else:
    block(0,-3,-.35,w+4,34,.69,sand)
    block(0,4,.12,w+2,11,.43,mats["stucco"])
    block(.8,-7,.105,w-2,8,.46,mats["stucco"])
    block(.8,-7,.343,w-2.5,7.5,.012,water("Alberca",2.45,.28),.003)
    block(-x-.2,-6,.195,1.75,12,.38,mats["timber"])
    # Edge bands, sun deck and stepping stones.
    for j in range(34):
        block(-x+1.7+(w-2.55)/34*(j+.5),-10.98,.35,(w-2.55)/34-.009,.42,.064,mats["stucco"],.005)
    for j in range(7):
        block(-x+1.14,-7+j*.81,.36,.94,.73,.075,mats["stucco"],.007)
    for j in range(8):
        block(-x+.65,-9+j*.88,.347,1.45,.86,.065,mats["stucco"],.009)
    for j in range(3):
        a=j*2.65-2.65
        block(a,-1.73,.49,1.75,1.1,.16,mats["timber"])
        block(a,-1.73,.68,1.67,1.04,.23,mats["stucco"],.085)
        block(a,-1.34,.9,1.67,.27,.39,mats["stucco"],.08)
    for side in [-1,1]:
        for j in range(38):
            a=r(.33,1.36)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=a,
                location=(side*(x+r(1.1,4.0)),r(-14,14),r(-1.4,-.56)))
            stone=bpy.context.object
            stone.scale=(r(.75,1.3),r(.6,1.5),r(.66,1.2))
            stone.rotation_euler=(r(0,3),r(0,3),r(0,3))
            stone.data.materials.append(mats["rock"])
greens=[material("Hoja"+str(i),c,.58) for i,c in enumerate([(.056,.112,.018),(.11,.19,.036),(.028,.076,.021),(.19,.27,.048)])]


def plant(origin,height,palm=False):
    groups=[([],[]) for _ in greens]
    o=V(origin)
    if palm:
        verts,faces=[],[]
        lean=V((r(-1.5,1.5),r(-1.2,1.2),0))
        for i in range(41):
            a=i/40
            center=o+lean*a*a+V((0,0,height*a))
            rad=.093+.095*(1-a)**4+.018*(i%2)
            for j in range(10):
                verts.append(center+V((rad*cos(j*pi/5),rad*sin(j*pi/5),0)))
                n=i*10+j
                if i:
                    nxt=i*10+(j+1)%10
                    faces.append((n-10,nxt-10,nxt,n))
        mesh("Tronco",verts,faces,mats["timber"])
        o=center
    for j in range(24 if palm else 14):
        a=j*2.4+r(-.2,.2)
        e=V((cos(a),sin(a),0))
        side=V((-sin(a),cos(a),0))
        up=V((0,0,1))
        length=r(2.1,3.15) if palm else r(.7,1.1)*height
        incline=r(.25,1.42)
        v,f=rng.choice(groups)
        def strip(p,q,d):
            n=len(v)
            v.extend((p-d,p+d,q))
            f.append((n,n+1,n+2))
        for i in range(1,26 if palm else 8):
            t=i/(25 if palm else 7)
            mid=o+length*(e*t*(1.2-incline*.56)+up*(incline*t-(.99 if palm else .33)*t*t))
            if i==1:
                prev=o
            span=(sin(t*pi)**.56)*length*(.14 if palm else .105)
            n=len(v)
            s=side*(.023 if palm else span)
            v.extend((prev-s,prev+s,mid+s,mid-s))
            f.append((n,n+1,n+2,n+3))
            if palm:
                for sign in [-1,1]:
                    tip=mid+span*(side*sign+e*.69-up*r(.28,1.17))
                    strip(mid,tip,e*r(.035,.085))
            prev=mid
    for i,(v,f) in enumerate(groups):
        if v:
            mesh("Palma" if palm else "Agave",v,f,greens[i])


if estate:
    for u in estate["condos"]:
        c=u["x"][1]
        y=u["terraza_desde"]
        for i in range(estate["niveles"]):
            z=estate["altura_nivel"]*i+(.16 if i==0 else 0)
            for j in range(4):
                plant((c+r(-.71,-.24),y+r(.34,.79),z+.45),r(.6,1.16))
    # Irregular tree crowns as instanced foliage in the background.
    leaves=[]
    for i in range(6):
        verts=[]
        faces=[]
        for j in range(2450):
            a,b,c=r(-1,1),r(-1,1),r(-1,1)
            if a*a+b*b+c*c>1:continue
            # Small radial leaf clusters on a rough ellipsoid.
            p=V((a,b,c)).normalized()
            p*=.93+.069*sin(11*p.x+3*p.y)+.045*cos(13*p.z)+r(-.05,.05)
            ang=r(0,2*pi)
            radius=r(.04,.105)
            dr=V((cos(ang)*radius,sin(ang)*radius,r(-.035,.058)))
            dv=V((-dr.y*.63,dr.x*.63,r(-.023,.023)))
            idx=len(verts)
            verts.extend((p-dr,p+dv,p+dr,p-dv,p+V((0,0,.018))))
            for k in range(4):
                faces.append((idx+k,idx+(k+1)%4,idx+4))
        data=bpy.data.meshes.new("Follaje")
        data.from_pydata(verts,[],faces)
        for green in greens:
            data.materials.append(green)
        for j,polygon in enumerate(data.polygons):
            if j%4==0:
                shade=i%len(greens) if rng.random()<.64 else rng.randrange(len(greens))
            polygon.material_index=shade
        leaves.append(data)
    def crown(a,b,z,radius):
        obj=bpy.data.objects.new("Copa",rng.choice(leaves))
        scene.collection.objects.link(obj)
        obj.location=(a,b,z)
        obj.scale=(radius,radius,radius*.78)
        obj.rotation_euler.z=r(0,6)
    for j in range(310):
        a=r(-52,w+30)
        b0=r(end+3,end+62)
        size=r(3.7,6.1)
        crown(a,b0,(b0-end)*.32+size*.45+2*sin(a*.21),size)
    for j in range(100):
        side=rng.choice((-1,1))
        a=x+side*r(x+2,x+17)
        b0=r(-3,end+10)
        size=r(1.65,3.8)
        crown(a,b0,size*.41,size)
    for j in range(86):
        a=r(.1,w-.15)
        crown(a,r(-1.28,-.6),.18,r(.31,.74))
    for i in range(46):
        plant((r(-20,w+20),r(end+1,end+25),-.06),r(6,17),True)
    for i in range(165):
        plant((r(-14,w+14),r(end-2,end+10),-.04),r(2.9,6.2))
    for x0,y0 in [(-2,6),(w+2,4),(w+2,9),(w+4,16),(-5,3),(-4,17),(-2,12),
                  (4.48,7),(12.9,10),(21.34,11),(29.8,10),(34.55,13.3)]:
        plant((x0,y0,0),r(6.5,12),True)
        for i in range(13):
            plant((x0+r(-.4,.4),y0+r(-1.8,1.8),.06),r(.55,1.8))
    for i in range(105):
        plant((r(-7,w+7),r(-.96,-.22),-.06),r(.52,1.4))
    for i in range(60):
        plant((r(-7,w+7),r(-1.4,-1.05),-.06),r(.36,.81))
    for i in range(75):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=r(.41,1.16),
            location=(r(-20,w+20),r(-10.25,-8.35),r(-1.06,-.55)))
        stone=bpy.context.object
        stone.rotation_euler=(r(0,3),r(0,3),r(0,3))
        stone.scale=(r(.72,1.8),r(.55,1.3),r(.65,1.12))
        for v in stone.data.vertices:
            v.co*=r(.78,1.17)
        for f in stone.data.polygons:
            f.use_smooth=True
        stone.data.materials.append(mats["rock"])
else:
    for xyz,h in [((x+1,-3,.1),10.6),((-x-1,5.5,0),7.2),((x+1.3,4,0),7.4),((-x-2.3,-7,.05),6.25),((x,-8,0),6.6)][:spec["palms"]]:
        plant(xyz,h,True)
    for side in (-1,1):
        for j in range(24):
            plant((side*(x+r(.7,1.73)),r(-13,9),.1),r(.62,1.6))
    for j in range(70):
        plant((r(-x,x),r(-15,-12),.07),r(.36,1.17))
    for level in range(0 if b.get("outline") else b["levels"]):
        for s in (-1,1):
            z=level*b["storey"]+.42
            a=s*(x-1.75)
            block(a,1,z+.21,1.62,.73,.42,mats["stucco"])
            for j in range(5):
                plant((a+r(-.55,.55),1+r(-.28,.28),z+.41),r(.52,1.12))
    # The half-height joinery, linen and lighting are staging, excluded from CAD.
    linen=material("Lino",(.85,.76,.61),scan=scans["stucco"],scale=.55)
    lamp=material("Luminaria",(.98,.73,.42))
    ls=lamp.node_tree.nodes["Principled BSDF"]
    ls.inputs["Emission Color"].default_value=(1,.55,.23,1)
    ls.inputs["Emission Strength"].default_value=4.2
    for level in range(0 if b.get("outline") else b["levels"]):
        floor=level*b["storey"]+.42
        for bay in range(3):
            span=(w-2.42)/3
            u=-x+1.21+bay*span
            # Warm ceiling slats and individual recessed strip lights.
            block(u+span/2,1.8,floor+b["storey"]-.54,span-.45,.037,.027,lamp,.006)
            for offset in (0,1):
                a=u+(.2 if offset==0 else span-1.45)
                curtain_width=(.78 if (bay+level+offset)%2 else 1.21)
                vv=[]
                for i in range(67):
                    y=b["terrace"]+.51+.052*sin(i*1.14)
                    for h in (floor+.085,floor+b["storey"]-.55):
                        vv.append((a+i*curtain_width/66,y,h))
                mesh("Cortina",vv,[(j,j+1,j+3,j+2) for j in range(0,132,2)],linen)
            if level:
                # Low timber frame with upholstered cushions and a coffee table.
                a=u+span*.55
                block(a,1.48,floor+.17,1.95,.76,.13,mats["timber"])
                block(a,1.48,floor+.31,1.88,.71,.18,linen,.07)
                block(a,1.79,floor+.52,1.91,.17,.43,linen,.075)
                block(a-1.45,1.34,floor+.19,.44,.44,.38,mats["timber"],.068)

    # A continuous, irregular shoreline behind the sun deck.
    for side in (-1,1):
        verts=[]
        grid=64
        for row in range(grid+1):
            for col in range(grid+1):
                a=col/grid
                dist=row/grid
                y=-18+34*dist
                wave=.18*sin(15*a+10*dist)+.08*sin(37*dist+11*a)+.05*sin(9*dist+51*a)
                z=-.45-4.4*a+wave+.57*sin(5.4*dist)**2-2.0*dist**4
                verts.append((side*(x+.6+12*a),y,z))
        faces=[]
        for row in range(grid):
            for col in range(grid):
                j=row*(grid+1)+col
                faces.append((j,j+1,j+grid+2,j+grid+1)[::side])
        shore=mesh("Dunas",verts,faces,sand)
        for face in shore.data.polygons:
            face.use_smooth=True

cam=spec["camera"]
pos=V(cam["position"])
aim=V(cam["aim"])
bpy.ops.object.camera_add(location=pos)
scene.camera=camera=bpy.context.object
camera.data.lens=cam["lens_mm"]
direction=aim-pos
direction.z=0
camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
camera.data.shift_y=(aim.z-pos.z)*camera.data.lens/(36*direction.length)
camera.data.dof.use_dof=True
camera.data.dof.focus_distance=direction.length
camera.data.dof.aperture_fstop=7.1
camera.data.clip_end=5000
# Sample a true dolly from the original viewpoint. The same transforms travel in GLB.
from mathutils import Matrix
frames=96
scene.render.fps=24
scene.frame_start=1
scene.frame_end=frames
path_xyz=[]
path_rot=[]
axis=Matrix.Rotation(-pi/2,4,'X')
for frame in range(1,frames+1):
    t=(frame-1)/(frames-1)
    f=t*t*(3-2*t)
    angle=.42*f
    radius=1-.16*f
    offset=pos-aim
    location=aim+V((radius*(offset.x*cos(angle)-offset.y*sin(angle)),
                    radius*(offset.x*sin(angle)+offset.y*cos(angle)),offset.z-1.65*f))
    ray=aim-location
    if not estate:
        ray.z=0
    camera.location=location
    camera.rotation_euler=ray.to_track_quat("-Z","Y").to_euler()
    camera.data.shift_y=0 if estate else (aim.z-location.z)*camera.data.lens/(36*ray.length)
    camera.data.dof.focus_distance=ray.length
    camera.keyframe_insert("location",frame=frame)
    camera.keyframe_insert("rotation_euler",frame=frame)
    camera.data.keyframe_insert("shift_y",frame=frame)
    camera.data.dof.keyframe_insert("focus_distance",frame=frame)
    path_xyz.append(list(axis@location))
    # glTF has no shift_y. Track the same subject using a perspective rotation.
    q=axis.to_quaternion() @ (aim-location).to_track_quat("-Z","Y")
    path_rot.append([q.x,q.y,q.z,q.w])
scene.frame_set(1)

bpy.ops.wm.save_as_mainfile(filepath=str(Path(output).resolve()),compress=True)


def bake_sun():
    """Bake static sun visibility into glTF COLOR_0. Preserve metric coordinates."""
    import struct
    from mathutils.bvhtree import BVHTree
    import numpy as np
    raw=Path(model).read_bytes()
    size=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+size])
    blob=bytearray(raw[28+size:])
    points=[]
    tris=[]
    primitive_data=[]
    # CAD writer emits linear, non-indexed triangles with identity node transforms.
    for piece in doc["meshes"]:
        primitive=piece["primitives"][0]
        def values(key):
            a=doc["accessors"][primitive["attributes"][key]]
            off=doc["bufferViews"][a["bufferView"]]["byteOffset"]
            return np.frombuffer(blob,dtype="<f4",count=a["count"]*3,offset=off).reshape(-1,3).copy()
        positions=values("POSITION")
        normals=values("NORMAL")
        primitive_data.append((primitive,positions,normals))
        if piece["name"]=="rail":
            continue
        start=len(points)
        points.extend(positions.tolist())
        tris.extend((i,i+1,i+2) for i in range(start,len(points),3))
    tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
    light=V((cos(el)*sin(az),sin(el),-cos(el)*cos(az)))
    for primitive,positions,normals in primitive_data:
        colors=bytearray()
        for pt,n in zip(positions,normals):
            normal=V(n)
            dot=normal.dot(light)
            blocked=dot>0 and tree.ray_cast(V(pt)+normal*.002,light,100)[0] is not None
            shade=.82+.13*normal.y
            if blocked:
                shade*=.51
            elif dot>0:
                shade+=dot*.20
            v=max(0,min(255,round(shade*255)))
            colors.extend((v,v,v,255))
        primitive["attributes"]["COLOR_0"]=len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]),componentType=5121,
                                     normalized=True,count=len(positions),type="VEC4"))
        doc["bufferViews"].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(colors),target=34962))
        blob.extend(colors)
    def add_data(values,kind):
        data=np.asarray(values,dtype="<f4")
        index=len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]),count=len(values),
            componentType=5126,type=kind,min=data.min(axis=0).tolist(),max=data.max(axis=0).tolist()))
        doc["bufferViews"].append(dict(buffer=0,byteOffset=len(blob),byteLength=data.nbytes))
        blob.extend(data.tobytes())
        return index
    node=len(doc["nodes"])
    doc["nodes"].append(dict(camera=0,name="Recorrido",translation=path_xyz[0],rotation=path_rot[0]))
    doc["scenes"][0]["nodes"].append(node)
    import math
    doc["cameras"]=[dict(name="Recorrido",type="perspective",perspective=dict(znear=.05,zfar=5000,
        aspectRatio=16/9,yfov=2*math.atan(36*9/(32*camera.data.lens))))]
    anim=dict(name="Costa",samplers=[],channels=[])
    time=add_data([[i/24] for i in range(frames)],"SCALAR")
    for key,values,kind in [("translation",path_xyz,"VEC3"),("rotation",path_rot,"VEC4")]:
        anim["channels"].append(dict(sampler=len(anim["samplers"]),target=dict(node=node,path=key)))
        anim["samplers"].append(dict(input=time,output=add_data(values,kind),interpolation="LINEAR"))
    doc["animations"]=[anim]
    doc["buffers"][0]["byteLength"]=len(blob)
    header=json.dumps(doc,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    Path(output).with_name("sun.glb").write_bytes(
        struct.pack("<4sIII4s",b"glTF",2,len(header)+len(blob)+28,len(header),b"JSON")
        +header+struct.pack("<I4s",len(blob),b"BIN\0")+blob)


bake_sun()
