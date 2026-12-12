"""Cycles EXR -> OIDN on linear light -> AgX display conversion, all outside the web client."""
import bpy
import numpy as np
from pathlib import Path
import sys
import subprocess
import tempfile

output = Path(sys.argv[sys.argv.index("--")+1]).resolve()
scene = bpy.context.scene
scene.render.filepath = str(output/"beauty.exr")
bpy.ops.render.render(write_still=True)
image = bpy.data.images.load(scene.render.filepath)
w,h = image.size
rgba = np.empty(w*h*4, dtype="f")
image.pixels.foreach_get(rgba)
with tempfile.TemporaryDirectory() as tmp:
    source, dest = Path(tmp)/"raw.pfm", Path(tmp)/"clean.pfm"
    with source.open("wb") as fp:
        fp.write(f"PF\n{w} {h}\n-1.0\n".encode())
        rgba.reshape(-1,4)[:,:3].astype("<f4").tofile(fp)
    subprocess.run(["oidnDenoise","--hdr",str(source),"-o",str(dest),
                    "--threads","6","--affinity","0"],check=True,timeout=180)
    with dest.open("rb") as fp:
        if fp.readline().strip()!=b"PF" or fp.readline().split()!=[str(w).encode(),str(h).encode()] or float(fp.readline())>=0:
            raise ValueError("PFM no válido")
        rgba.reshape(-1,4)[:,:3]=np.fromfile(fp,dtype="<f4").reshape(-1,3)
    image.pixels.foreach_set(rgba)
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    image.save_render(str(output/"coast.png"),scene=scene)
    scene.render.image_settings.file_format="JPEG"
    scene.render.image_settings.quality=84
    image.scale(1280,720)
    image.save_render(str(output/"cover.jpg"),scene=scene)
