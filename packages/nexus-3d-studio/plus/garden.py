"""Create a shared, low-poly potted fern using two procedural rules from Infinigen."""
from collections import defaultdict
import importlib.util
import math
import numpy as np
import trimesh
from chain.geometry import read, write
from .setup import TOOLS


def foliage():
    spec = importlib.util.spec_from_file_location('fern', TOOLS / 'fern.py')
    fern = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fern)
    rng = np.random.default_rng(737)
    blades = defaultdict(list)
    fronds = []
    state = np.random.get_state()
    try:
        np.random.seed(737)
        for _ in range(15):
            angle, tilt = rng.uniform(0, math.tau), rng.uniform(.23, 1.27)
            rot = [0, tilt, angle]
            if fern.check_vicinity(rot, fronds):
                continue
            fronds.append(rot)
            _, across, lift = fern.random_pinnae_level2_curvature()
            radial = np.array([np.cos(angle), 0., np.sin(angle)])
            side = np.array([-radial[2], 0., radial[0]])
            up = np.array([0., 1., 0.])
            height = rng.uniform(.72, 1.03)
            def point(t):
                return (radial*(.04+np.sin(tilt)*t**1.5*.61)
                        + up*(.49+height*(t-.69*np.sin(tilt)*t**2)))
            color = 'lima' if tilt < .63 else ('jade' if tilt < 1. else 'olivo')
            for t in np.linspace(.04, 1, 11):
                base, prev = point(t), point(t-.04 if t == .04 else t-.096)
                blades['nervios'].append([prev-.006*side, prev+.006*side, base+.004*side, base-.004*side])
                if t < .18:
                    continue
                length = .19*math.sin(math.pi*(t-.1))**.74
                for sign in [-1, 1]:
                    path = []
                    for j in range(6):
                        u = j/5
                        path.append(base+length*(sign*side*u + radial*(across[j]-.5+u*.51)
                                                 + up*(lift[j]-.25-.36*u*u)))
                    for j, (a, b) in enumerate(zip(path, path[1:])):
                        half = (radial+up*.85)*length*.11
                        x, y = half*math.sin(.4+j*.52), half*math.sin(.4+(j+1)*.52)
                        if j == 4:
                            y *= .05
                        blades[color].append([a-x, a+x, b+y, b-y])
    finally:
        np.random.set_state(state)
    parts = {}
    for key, strips in blades.items():
        vertices = np.array(strips).reshape(-1, 3)
        base = np.arange(len(strips))[:, None]*4
        faces = np.concatenate([base+[0, 1, 2], base+[0, 2, 3]])
        parts[key] = trimesh.Trimesh(vertices, faces, process=False)
    profile = [[0, 0], [.165, 0], [.249, .47], [.249, .51], [.22, .51], [.22, .47], [0, .47]]
    rotate = trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0])
    parts['barro'] = trimesh.creation.revolve(profile, sections=18).apply_transform(rotate)
    parts['tierra'] = trimesh.creation.cylinder(radius=.218, height=.012, sections=18).apply_transform(rotate)
    parts['tierra'].apply_translation([0., .478, 0.])
    return parts, len(fronds)


def build(estate, out):
    project = read(estate, 'site.json')
    parts, count = foliage()
    palette = dict(barro=[179, 119, 81], tierra=[74, 55, 43], nervios=[127, 148, 54],
                   olivo=[54, 88, 37], jade=[87, 127, 51], lima=[140, 166, 65])
    scene = trimesh.Scene()
    for k, mesh in parts.items():
        material = trimesh.visual.material.PBRMaterial(name=k, baseColorFactor=palette[k]+[255],
                                                      metallicFactor=0., roughnessFactor=.9, doubleSided=True)
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        scene.geometry[k] = mesh
    placed = 0
    for unit in project['condos']:
        x, end = unit['x']
        y, back = unit['terraza_desde'], unit['y'][0]
        scale = min(1., (end-x-.4)/1.55, (back-y-.22)/1.55)
        if scale < .36:
            continue
        for level in range(project['niveles']):
            factor = scale*(.84+.08*((unit['n']+level) % 3))
            center = [end-.14-.71*factor, level*project['altura_nivel']+(.16 if level == 0 else 0),
                      -(y+.14+.71*factor)]
            mat = trimesh.transformations.rotation_matrix(placed*2.4, [0, 1, 0])
            mat[:3, :3] *= factor
            mat[:3, 3] = center
            for k in parts:
                scene.graph.update(frame_to=f'fern-{placed}-{k}', matrix=mat, geometry=k)
            placed += 1
    if not placed:
        raise ValueError('No hay espacio para las jardineras de muestra')
    palms = landscape(scene, project['terreno']['frente'], max(v[1] for v in project['terreno']['poligono']))
    scene.export(out / 'jardin.glb', include_normals=True)
    saved = trimesh.load(out / 'jardin.glb', force='scene')
    if len(saved.graph.nodes_geometry) != placed*len(parts)+palms*4:
        raise ValueError('Instancias incompletas')
    return write(out, 'garden.json', dict(instances=placed, palms=palms, fronds=count, geometries=len(scene.geometry),
        faces_per_plant=sum(len(m.faces) for m in parts.values()), conceptual=True))


def landscape(scene, width, depth):
    """Shared stylized palms just outside the plot. Never modify terrain or shadow inputs."""
    rng = np.random.default_rng(110)
    def add(name, mesh, color):
        material = trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=color+[255],
                                                      metallicFactor=0., roughnessFactor=.9, doubleSided=True)
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        scene.geometry[name] = mesh
    bark = []
    for j in range(14):
        t = j/14
        bark.append(trimesh.creation.cylinder(radius=.18-.078*t, sections=9,
            segment=[[.82*t*t, 6.6*t-.025, 0.], [.82*(t+1/14)**2, 6.6*(t+1/14), 0.]]))
    add('corteza', trimesh.util.concatenate(bark), [127, 99, 71])
    groups = [[], [], []]
    up = np.array([0., 1., 0.])
    for i in range(21):
        az = i*2.4
        radial = np.array([np.cos(az), 0., np.sin(az)])
        side = np.array([-radial[2], 0., radial[0]])
        reach = rng.uniform(2.05, 3.)*(1.-.56*(i/21)**4)
        def stem(t):
            return ([.82, 6.6, 0.]+radial*reach*t+up*(t*(.26+4*i/21)-2.1*t*t))
        for k in range(20):
            t = k/20
            origin = stem(t)
            groups[i%3].append([origin-.03*side, origin+.03*side, stem(t+.05)+.02*side, stem(t+.05)-.02*side])
            for sign in [-1, 1]:
                span = rng.uniform(.32, .52)*math.sin(math.pi*(.05+.91*t))**.55
                tip = origin+span*(sign*side+radial*(.45+t)-up*rng.uniform(.43, 1.12))
                groups[i%3].append([origin, stem(t+.05), tip+.025*radial, tip])
    for j, group in enumerate(groups):
        base = np.arange(len(group))[:, None]*4
        mesh = trimesh.Trimesh(np.asarray(group).reshape(-1, 3),
            np.concatenate([base+[0, 1, 2], base+[0, 2, 3]]), process=False)
        add('palma'+str(j), mesh, [[53, 89, 51], [83, 116, 54], [111, 137, 64]][j])
    sites = [(-2.2, 3), (-7., 6), (-4., 14), (-12., 12), (-8., 21), (width+3., 5), (width+8., 8),
             (width+6., 14), (width+3., 22), *[(x, depth+5+rng.uniform(0, 5)) for x in range(-8, int(width)+9, 4)]]
    for i, (x, y) in enumerate(sites):
        mat = trimesh.transformations.rotation_matrix(rng.uniform(0, 6.28), [0, 1, 0])
        mat[:3, :3] *= rng.uniform(.83, 1.6)
        mat[:3, 3] = [x, -.37, -y]
        for key in ['corteza', 'palma0', 'palma1', 'palma2']:
            scene.graph.update(frame_to=f'concept-{i}-{key}', matrix=mat, geometry=key)
    return len(sites)
