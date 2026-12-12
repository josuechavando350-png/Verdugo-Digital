// Reject footage from a different build, even when the camera name matches.
import {createHash} from 'node:crypto'
import fs from 'node:fs/promises'
import path from 'node:path'
const sha=bytes=>createHash('sha256').update(bytes).digest('hex')
export async function clip(base) {
 const file=name=>fs.readFile(path.join(base,name))
 const meta=JSON.parse(await file('video/manifest.json'))
 const scene=await file('scene/manifest.json')
 const video=await file('video/recorrido.mp4')
 if(meta.inputs.scene!==sha(scene) || JSON.parse(scene).scene_sha256!==meta.scene_sha256 ||
    sha(video)!==meta.sha256['recorrido.mp4']) throw Error('El recorrido no corresponde a la escena')
 return video
}
