"""DWG is an exchange format only. Use the read-back boundaries downstream."""
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from .geometry import read,write
from .setup import digest

def rings(drawing):
    if drawing.units!=6:
        raise ValueError('Se requieren metros en el dibujo')
    items=[]
    for line in drawing.modelspace().query('LWPOLYLINE'):
        if not line.closed or line.has_arc or line.dxf.elevation:
            raise ValueError('Contorno CAD inválido')
        items.append((line.dxf.layer,[[float(x),float(y)] for x,y in line.get_points('xy')]))
    return items

def build(base,out):
    import ezdxf
    drawing=ezdxf.readfile(base/'conjunto.dxf')
    expected=rings(drawing)
    dest=out/'huellas.dwg'
    with tempfile.TemporaryDirectory(dir=out) as temp:
        folder=Path(temp)
        # Keep the annotated DXF intact. Only closed 2D outlines pass through DWG.
        copy=ezdxf.new('R2000',units=6)
        for layer,vertices in expected:
            if not copy.layers.has_entry(layer):
                copy.layers.add(layer)
            copy.modelspace().add_lwpolyline(vertices,close=True,dxfattribs={'layer':layer})
        copy.saveas(folder/'outline.dxf')
        warnings=[]
        for tool,options,src,dst in [('dxf2dwg',['--as','r2000'],folder/'outline.dxf',dest),
                                     ('dwg2dxf',[],dest,folder/'readback.dxf')]:
            result=subprocess.run([tool,*options,'-o',dst,src],check=True,timeout=40,capture_output=True,text=True)
            warnings.extend(line for line in result.stderr.splitlines() if 'Warning:' in line)
        if dest.read_bytes()[:6]!=b'AC1015':
            raise ValueError('Cabecera DWG inesperada')
        decoded=rings(ezdxf.readfile(folder/'readback.dxf'))
    if (not expected or len(expected)!=len(decoded) or any(a!=b or len(v)!=len(w) or
         not np.allclose(v,w,atol=1.e-6,rtol=0) for (a,v),(b,w) in zip(expected,decoded))):
        raise ValueError('La conversión modificó el plano')
    [plot]=[v for layer,v in decoded if layer=='PREDIO']
    modules=[v for layer,v in decoded if layer=='MODULOS']
    site=read(base,'site.json')
    if not np.allclose(plot,site['terreno']['poligono'],atol=1.e-6,rtol=0) or len(modules)!=len(site['condos']):
        raise ValueError('Linderos o módulos incompatibles')
    zones={}
    for u in site['condos']:
        matches=[v for v in modules if np.allclose([np.min(v,axis=0),np.max(v,axis=0)],
            np.array([u['x'],u['y']]).T,rtol=0,atol=1.e-6)]
        if len(matches)!=1:
            raise ValueError('No se pudo identificar una huella')
        zones[u['n']]=matches[0]
    write(out,'plot.json',dict(plot=plot,modules=zones,rings=len(expected),warnings=warnings,
        source=digest(base/'conjunto.dxf'),dwg=digest(dest),units='m'))
