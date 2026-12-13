"""Cross-check camera targets against the CAD plot and sample the reconstructed surface."""
import numpy as np
from .geometry import read,write
from .setup import digest

def build(base,out):
    rows=read(out,'units.json')
    inspection=read(out,'inspection.json')
    if not inspection['triangles'] or not inspection['materials']:
        raise ValueError('No se verificó la maqueta')
    plot=read(out,'plot.json')
    focus={r['n']:r for r in read(out,'focus.json')}
    site=read(base,'site.json')
    layout={u['n']:u for u in site['condos']}
    if set(focus)!=set(layout) or set(map(int,plot['modules']))!=set(layout):
        raise ValueError('Módulo sin correspondencia en el plano')
    field=None
    if (out/'reference.json').exists():
        quality=read(out,'survey/quality.json')
        fit=read(out,'fit/metrics.json')
        if (not fit['accepted'] or read(out,'fit/manifest.json')['inputs']['survey']!=digest(out/'survey/manifest.json')
            or read(out,'reference.json')['dwg']!=plot['dwg']):
            raise ValueError('No coinciden la nube y el proyecto')
        grid=np.load(out/'survey/surface.npy',allow_pickle=False)
        if inspection['splats']['count']!=quality['mesh']['splats']:
            raise ValueError('Nube de otro proyecto')
        patches=read(out,'patches.json')
        field=dict(median=inspection['splats']['percentiles']['p50'],synthetic=quality['synthetic'],bounds=[quality['lower'],quality['upper']],
            range=quality['elevation_range_m'],samples=quality['mesh']['splats'],views=quality['registered'],
            earthwork=quality['earthwork'],level=round(quality['elevation_range_m'][1]+.12,3),
            delta_db=round(fit['fit_psnr_db']-fit['initial_psnr_db'],3))
    cameras={r['n']:r for r in read(out,'camera.json')['stops']}
    stops=[]
    for item in rows:
        n=item['n']
        x,y=focus[n]['xy']
        ring=plot['modules'][str(n)]
        if not np.allclose([x,y],np.mean(ring,axis=0),rtol=0,atol=.00001):
            raise ValueError('La cámara apunta fuera de la huella CAD')
        stop=dict(n=n,pose=cameras[n],x=x,y=y,front=layout[n]['terraza_desde'],width=float(np.ptp(ring,axis=0)[0]))
        if field:
            j,i=np.rint(([x,y]-grid[0,0,:2])/quality['grid']['cell_m']).astype(int)
            if not 0<=i<grid.shape[0] or not 0<=j<grid.shape[1]:
                raise ValueError('Módulo fuera de la reconstrucción')
            stop['patch']=patches['units'][str(n)]
            stop['height']=round(float(grid[i,j,2]),3)
        stops.append(stop)
    if {s['n'] for s in stops}!=set(layout) or len(stops)!=len(layout):
        raise ValueError('Inventario y cámaras no coinciden')
    write(out,'walk.json',dict(stops=sorted(stops,key=lambda s:s['x']),field=field,plot=plot['plot']))
