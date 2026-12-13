"""Interchange of a local point cloud and an independent quad editing surface."""
import io
import json
import os
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
from .setup import HERE, TOOLS
from chain.geometry import write


def cloud(source, out):
    points = trimesh.load(source / 'survey/nube.ply', process=False)
    xyz = np.asarray(points.vertices)
    if (not len(xyz) or not np.isfinite(xyz).all() or len(points.colors) != len(xyz)
            or len(xyz) > 5_000_000):
        raise ValueError('Nube vacía o no válida')
    path = out / 'nube.las'
    data = dict(position=xyz.ravel().tolist(), rgba=points.colors.ravel().tolist())
    subprocess.run(['node', HERE / 'export.mjs', path], input=json.dumps(data).encode(), check=True, timeout=90)
    rows = subprocess.check_output([TOOLS / 'lidar', path], timeout=60)
    back = np.loadtxt(io.BytesIO(rows), ndmin=2)
    if back.shape != (len(xyz), 6) or not np.array_equal(points.colors[:, :3].astype(int)*255, back[:, 3:]):
        raise ValueError('Se perdieron puntos o canales de color')
    error = float(abs(xyz-back[:, :3]).max())
    if not error <= .001001:
        raise ValueError('La nube LAS rebasó la precisión de cuantización')
    return write(out, 'cloud.json', dict(points=len(xyz), max_axis_error_m=round(error, 8),
                                         rgb=True, crs=None, format='LAS 1.2 / 2', unit='m'))


def remesh(source, out):
    mesh = trimesh.load(source / 'survey/terreno.glb', force='mesh')
    path = out / 'terreno.obj'
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        obj = Path(tmp) / 'terrain.obj'
        mesh.export(obj, include_color=False, include_texture=False)
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', LD_LIBRARY_PATH=str(TOOLS / 'qt'),
                   QT_QPA_PLATFORM_PLUGIN_PATH='/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms')
        subprocess.run([TOOLS / 'autoremesher', '-i', obj, '-o', path, '--target-quads', '2000'],
                       env=env, check=True, timeout=180, stdout=subprocess.DEVNULL)
    faces = [v.split()[1:] for v in path.read_text().splitlines() if v.startswith('f ')]
    quads = sum(len(f) == 4 and len(set(f)) == 4 for f in faces)
    target = trimesh.load(path, force='mesh', process=False)
    if (not faces or quads < .8*len(faces) or not np.isfinite(target.vertices).all()
            or not len(faces) < len(mesh.faces) or target.area <= 0):
        raise ValueError('No se produjo una superficie editable')
    # Y-up GLB. Test the original grid, counting misses separately at the new border.
    origins = mesh.vertices.copy()
    origins[:, 1] = max(mesh.bounds[1, 1], target.bounds[1, 1])+1
    rays = np.tile([0., -1., 0.], (len(origins), 1))
    hits, indices, _ = RayMeshIntersector(target).intersects_location(origins, rays, multiple_hits=False)
    delta = np.abs(hits[:, 1] - mesh.vertices[indices, 1])
    coverage = len(hits)/len(origins)
    if coverage < .9 or np.quantile(delta, .95) > .15:
        raise ValueError('La retopología difiere demasiado del relieve de referencia')
    return write(out, 'retopo.json', dict(original_triangles=len(mesh.faces), quads=quads,
        faces=len(faces), coverage=round(coverage, 5), missed=len(origins)-len(hits),
        sampled=len(origins), p95_m=round(float(np.quantile(delta, .95)), 5),
        max_m=round(float(delta.max()), 5), axis='Y up', unit='m'))
