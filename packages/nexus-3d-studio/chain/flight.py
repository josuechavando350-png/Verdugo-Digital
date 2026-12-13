"""Capture and fit under the same CAD coordinate system as the estate."""
from pathlib import Path
import sys
import numpy as np
from pydantic import Field,BaseModel,ConfigDict
from .geometry import read,write
from .setup import digest
from .offline import verify

class Anchor(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    lat:float=Field(ge=-80,le=84)
    lon:float=Field(ge=-180,le=180)
    axes:str=Field(pattern='^east-north$')

def inputs(folder,synthetic):
    from survey import Calibration
    video,controls=folder/('laboratorio.mp4' if synthetic else 'video.mp4'),folder/'control.json'
    if any(p.is_symlink() or not p.is_file() for p in (video,controls)) or controls.stat().st_size>500000:
        raise ValueError('Faltan grabación y controles locales')
    cal=Calibration.model_validate_json(controls.read_bytes())
    if cal.synthetic!=synthetic or cal.video_sha256!=digest(video):
        raise ValueError('Origen o calibración incorrectos')
    return video,controls

def build(base,out,mode,folder):
    import survey
    demo=mode=='demo'
    plot=read(out,'plot.json')
    if plot['dwg']!=digest(out/'huellas.dwg'):
        raise ValueError('No coincide el DWG')
    ring=plot['plot']
    limits=np.array([np.min(ring,axis=0),np.max(ring,axis=0)])
    if demo:
        from survey_fixture import render
        render(folder,center=limits.mean(axis=0).tolist())
        site=read(base,'visual.json')['site']
        anchor=Anchor(lat=site['lat'],lon=site['lon'],axes='east-north')
    else:
        origin=folder/'origin.json'
        if origin.is_symlink() or origin.stat().st_size>1000:
            raise ValueError('Origen fuera de rango')
        anchor=Anchor.model_validate_json(origin.read_bytes())
    video,controls=inputs(folder,demo)
    survey.reconstruct(video,controls,out/'plot.json',base/'master.glb',out,anchor,'estate',
                       *np.ptp(limits,axis=0),plot=ring)
    q=read(out,'survey/quality.json')
    if q['synthetic']!=demo or q['max_gap_m']>2.5 or max(q['check_m'])>.15:
        raise ValueError('La captura no cubre el proyecto')
    write(out,'reference.json',dict(synthetic=demo,origin=anchor.model_dump(),validated=False,
              dwg=plot['dwg'],geometry=digest(base/'master.glb'),survey=digest(out/'survey/manifest.json')))

if __name__=='__main__':
    verify()
    stage,source,dest,mode,folder=sys.argv[1:]
    base,out,folder=map(Path,(source,dest,folder))
    if stage=='survey':
        build(base,out,mode,folder)
    elif stage=='fit':
        from fitting import fit
        fit(*inputs(folder,mode=='demo'),out)
    else:
        raise ValueError('Fase desconocida')
