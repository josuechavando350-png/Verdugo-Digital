"""Local capture intake. No network, no reconstruction and no remote submission."""
import json
import math
import subprocess
import tempfile
from hashlib import file_digest
from pathlib import Path
from time import monotonic

import numpy as np


def fingerprint(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def inspect_capture(source, base, distance=None):
    start = monotonic()
    source = source.resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in {".mp4", ".mov", ".m4v", ".webm"}:
        raise ValueError("Se necesita un archivo de video local")
    if distance is not None and (not math.isfinite(distance) or distance <= 0):
        raise ValueError("La referencia debe ser una distancia positiva en metros")
    before = fingerprint(source)
    probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-protocol_whitelist","file",
        "-select_streams","v:0","-show_entries","stream=width,height,duration,codec_name:format=duration",
        "-of","json",str(source)], timeout=60))
    if not probe.get("streams"):
        raise ValueError("El archivo no contiene video")
    stream = probe["streams"][0]
    duration = float(stream.get("duration", probe.get("format",{}).get("duration",0)))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Duración desconocida")
    reasons = []
    if duration < 119.9:
        reasons.append("Falta una toma continua de dos minutos")
    if distance is None:
        reasons.append("Falta la distancia medida entre dos puntos visibles")
    # Bound memory and decoding to one 120 second sample. Do not store pictures in the report.
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","file",
        "-threads","2","-i",str(source),"-t","120","-map","0:v:0","-an","-vf",
        "fps=2,scale=96:54:flags=area,format=gray","-frames:v","240","-f","rawvideo","pipe:1"], timeout=360)
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1,54,96).astype(float)
    if len(frames) < 239:
        reasons.append("Muestras insuficientes tras la decodificación")
    diffs = np.abs(np.diff(frames, axis=0)).mean(axis=(1,2))
    fraction = float(np.mean(diffs<.75)) if len(diffs) else 1.
    if fraction > .8:
        reasons.append("Predominan cuadros casi inmóviles")
    if fingerprint(source) != before:
        raise ValueError("El archivo cambió durante el análisis")
    report = dict(stage="capture-preflight",source_sha256=before,
        duration_s=duration,width=stream["width"],height=stream["height"],codec=stream["codec_name"],
        distance_m=distance,frames_sampled=len(frames),sample_hz=2,near_static_fraction=round(fraction,5),
        large_changes_s=[round((i+1)/2, 1) for i,d in enumerate(diffs) if d>45],
        status="incompleto" if reasons else "requiere revisión visual",reasons=reasons,
        overlap="sin medir",scale="sin aplicar",reconstructed=False,uploaded=False)
    dest = base/"capture-preflight"
    dest.mkdir(exist_ok=True, parents=True)
    if dest.is_symlink():
        raise ValueError("Destino externo")
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        folder = Path(tmp)
        path = folder/"revision.json"
        path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
        manifest = dict(stage=report["stage"],source_sha256=before,sha256={path.name:fingerprint(path)},
            licenses="THIRD_PARTY.md",seconds=round(monotonic()-start,3),
            versions={tool:subprocess.check_output([tool,"-version"],text=True,timeout=8).splitlines()[0]
                      for tool in ("ffmpeg","ffprobe")})
        meta = folder/"manifest.json"
        meta.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
        path.replace(dest/path.name)
        meta.replace(dest/meta.name)
    return report
