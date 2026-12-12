"""Encode only real frames, without a frame interpolation model."""
from pathlib import Path
import subprocess
import tempfile
import json


def render_clip(base, out):
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        subprocess.run(["blender","--background","--disable-autoexec",str(base/"scene/studio.blend"),
                        "-t","7","--python-exit-code","1","-P","film.py","--",tmp,"video"],
                       check=True,timeout=3600)
        if len(list(Path(tmp).glob("frame-*.png")))!=96:
            raise ValueError("Faltan cuadros de cámara")
        dest=out/"recorrido.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-framerate","24","-start_number","1","-i",
                        str(Path(tmp)/"frame-%03d.png"),"-an","-c:v","libx264","-preset","medium","-crf","16",
                        "-g","8","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)],
                       check=True,timeout=150)
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
              "-show_entries","stream=width,height,nb_frames,avg_frame_rate,duration","-of","json",str(dest)]))["streams"][0]
        if int(meta["nb_frames"])!=96 or meta["avg_frame_rate"]!="24/1":
            raise ValueError("Duración inválida")
        return meta
