"""Read back the tested demo, mobile review round trip and optional tour."""
import json
import subprocess
import sys
from pathlib import Path

from checks import dxf_dims, pdf_dims, compare
from intake import digest, write
from spec import read


def evidence(portable):
    root = Path("out")
    demo = root/"costa-demo"
    source = demo/"plan-out/planta.pdf"
    review = root/"revision-verificada"
    scene = next((review/"confirmado").glob("*.yaml"))
    spec = read(scene)
    proposal = review/"plan-in/propuesta.json"
    if spec.review.source_sha256 != digest(source) or spec.review.proposal_sha256 != digest(proposal):
        raise ValueError("La revisión no corresponde a la planta")
    checks = dict(pdf=pdf_dims(review/"plan-out/planta.pdf"), dxf=dxf_dims(review/"plan-out/planta.dxf"))
    errors = {k:compare(spec.building.dimensions(),v) for k,v in checks.items()}
    video = demo/"video/recorrido.mp4"
    meta = json.loads((video.parent/"manifest.json").read_text())
    if meta["sha256"][video.name] != digest(video) or meta["inputs"]["scene"] != digest(demo/"scene/manifest.json"):
        raise ValueError("Video ajeno a la demostración")
    md5 = subprocess.check_output(["ffmpeg","-v","error","-nostdin","-i",str(video),
                                   "-f","framemd5","-"],text=True,timeout=45)
    unique = len({line.split(",")[-1] for line in md5.splitlines() if not line.startswith("#")})
    if unique != 96:
        raise ValueError("Se detectaron cuadros repetidos")
    files = [scene, proposal, source, video, review/"plan-in/revisar.html", review/"plan-out/planta.pdf",
             review/"plan-out/planta.dxf", root/"review-test/revision.png",
             root/"tour-qa/mobile.png", root/"tour-qa/model.png"]
    return dict(review=dict(dimensions_m=checks, errors_mm=errors, synthetic_decision=True),
                video=dict(**meta["result"], unique_decoded_frames=unique, seconds=meta["seconds"]),
                mobile_video=json.loads((root/"tour-qa/mobile.json").read_text()),
                sha256={str(p.relative_to(root)):digest(p) for p in files} | {portable.name:digest(portable)})


if __name__=="__main__":
    write(Path("evidence/local.json"), evidence(Path(sys.argv[1])))
