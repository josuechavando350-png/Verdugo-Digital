"""Screen anchors are camera projections, not hand-placed map markers."""
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from pathlib import Path
import sys
import json
import bpy

root=Path(sys.argv[-1])
estate=json.loads((root/"visual.json").read_bytes())["estate"]
scene=bpy.context.scene
pins={}
for unit in estate["condos"]:
    xyz=Vector((sum(unit["x"])/2,unit["terraza_desde"],estate["niveles"]*estate["altura_nivel"]))
    x,y,z=world_to_camera_view(scene,scene.camera,xyz)
    if z<=0 or not (0<x<1 and 0<y<1):
        raise ValueError("La cámara deja un módulo fuera del encuadre")
    pins[str(unit["n"])]=[x,1-y]
(root/"pins.json").write_text(json.dumps(pins))
