"""Direct geometric sun, independent of sky conditions. All coordinates in local XYZ."""
import subprocess
import numpy as np
import pandas as pd
import pvlib
import trimesh
from chain.geometry import read, write
from .setup import TOOLS


def triangles(parts):
    for part in parts:
        if part['material'] in ('glass', 'rail'):
            continue
        a, b = np.array(part['ring'])[::2]
        low = np.r_[a, part['z0']]
        high = np.r_[b, part['z1']]
        yield trimesh.creation.box(extents=high-low).apply_translation((high+low)/2).triangles


def trace(faces, points, sun):
    lines = [f'{len(faces)} {len(points)} {len(sun)}']
    for array in [faces, points, sun]:
        lines.append(' '.join(map(str, np.asarray(array).ravel())))
    raw = subprocess.check_output([TOOLS / 'solar'], input='\n'.join(lines).encode(), timeout=180)
    bits = np.frombuffer(raw.replace(b'\n', b''), np.uint8) - 48
    if np.any(bits > 1):
        raise ValueError('Respuesta solar no válida')
    return bits.reshape(len(points), len(sun))


def solar(estate, out):
    site = read(estate, 'visual.json')['site']
    model = read(estate, 'site.json')
    dates = ['2026-03-20', '2026-06-21', '2026-12-21']
    times = pd.DatetimeIndex([pd.Timestamp(d, tz='America/Mexico_City') + pd.Timedelta(minutes=m)
                              for d in dates for m in range(6*60+7, 19*60, 15)])
    sun = pvlib.solarposition.get_solarposition(times, site['lat'], site['lon'])
    az, el = np.deg2rad(sun.azimuth), np.deg2rad(sun.apparent_elevation)
    rays = np.c_[np.sin(az)*np.cos(el), np.cos(az)*np.cos(el), np.sin(el)]
    grid = []
    for u in model['condos']:
        for i in range(model['niveles']):
            for a in (.2, .5, .8):
                for b in (.2, .5, .8):
                    grid.append([np.interp(a, [0, 1], u['x']),
                                 np.interp(b, [0, 1], [u['terraza_desde'], u['y'][0]]),
                                 i*model['altura_nivel']+1.1 + (.16 if i == 0 else 0)])
    surfaces = np.vstack(list(triangles(read(estate, 'parts.json'))))
    result = trace(surfaces, grid, rays).reshape(len(model['condos']), model['niveles'], 9, len(dates), 52)
    # Hours are the average across nine points, never the sum across points.
    hours = result.mean(axis=2).sum(axis=-1)/4
    return write(out, 'sun.json', dict(dates=dates, minutes=15, first='06:07', north='+Y',
        verified=False, grid=9, rays=int(result.size), samples=rays.reshape(3, 52, 3).round(7).tolist(),
        units={str(u['n']): h.round(2).tolist() for u, h in zip(model['condos'], hours, strict=True)}))
