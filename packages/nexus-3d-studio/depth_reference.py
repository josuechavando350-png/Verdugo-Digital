"""Independent reference at pixel centres from the actual Blender camera."""
import sys
import bpy
import numpy as np
scene=bpy.context.scene
camera=scene.camera
deps=bpy.context.evaluated_depsgraph_get()
origin=camera.matrix_world.translation
frame=camera.data.view_frame(scene=scene)
right,lower,_,upper=frame
grid=np.zeros((72,128))
for j in range(grid.shape[0]):
    for i in range(grid.shape[1]):
        point=upper+(right-upper)*((i+.5)/128)+(lower-right)*((j+.5)/72)
        ray=(camera.matrix_world@point-origin).normalized()
        hit,xyz,*_=scene.ray_cast(deps,origin,ray,distance=300)
        if hit:
            grid[j,i]=-(camera.matrix_world.inverted()@xyz).z
np.save(sys.argv[-1],grid,allow_pickle=False)
