// Attach a separate, verified optional video to a copy of an existing site.
import fs from 'node:fs/promises'
import path from 'node:path'
import {createHash} from 'node:crypto'
import {clip} from './clip.mjs'
const [base,output]=process.argv.slice(2)
const web=JSON.parse(await fs.readFile(path.join(base,'web/manifest.json'),'utf8'))
const meta=JSON.parse(await fs.readFile(path.join(base,'video/manifest.json'),'utf8'))
if(web.inputs.scene!==meta.inputs.scene || web.scene_sha256!==meta.scene_sha256) throw Error('Escenas diferentes')
const video=await clip(base)
const site=path.resolve(base,'web/site')
for(const [name,digest] of Object.entries(web.sha256)) {
 const file=path.resolve(base,'web',name)
 if(!file.startsWith(site+path.sep)) continue
 if(createHash('sha256').update(await fs.readFile(file)).digest('hex')!==digest) throw Error(name)
}
await fs.mkdir(output)
await fs.cp(site,output,{recursive:true})
const index=path.join(output,'index.html')
const html=await fs.readFile(index,'utf8')
await fs.writeFile(index,html.replace('<body>','<body data-video="./recorrido.mp4">'))
await fs.writeFile(path.join(output,'recorrido.mp4'),video)
