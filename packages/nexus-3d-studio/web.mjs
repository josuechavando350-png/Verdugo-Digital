import {clip} from './clip.mjs'
import {surfaceMaps} from './surfaces.mjs'
import {KHRTextureBasisu} from '@gltf-transform/extensions'
import fs from 'node:fs/promises'
import path from 'node:path'
import {NodeIO} from '@gltf-transform/core'
import {weld, dedup, prune, reorder} from '@gltf-transform/functions'
import {MeshoptEncoder} from 'meshoptimizer'
import {build} from 'vite'
import validator from 'gltf-validator'
const [source,base,out] = process.argv.slice(2)
const {building:b,materials,outputs}=JSON.parse(await fs.readFile(source,'utf8'))
const dist=path.resolve(out,'site')
await MeshoptEncoder.ready
const io=new NodeIO().registerExtensions([KHRTextureBasisu])
const doc=await io.read(path.join(base,'scene/sun.glb'))
await surfaceMaps(doc,materials)
await doc.transform(weld(),dedup(),prune(),reorder({encoder: MeshoptEncoder,target:'size'}))
const binary=await io.writeBinary(doc)
const report=await validator.validateBytes(binary,{maxIssues:0,uri:'building.glb'})
console.log(report.issues.messages.slice(0,3))
if(report.issues.numErrors || binary.length>15000000) throw Error(JSON.stringify(report.issues))
await fs.writeFile(path.join(out,'validator.json'),JSON.stringify(report,null,2))
const values={LEVELS:b.levels,WIDTH:b.width.toFixed(3),DEPTH:b.depth.toFixed(3),HEIGHT:(b.levels*b.storey+.42).toFixed(3)}
const htmlPlugin={name:'scene',transformIndexHtml(html){
  if(outputs.includes('video')) html=html.replace('<body>','<body data-video="./recorrido.mp4">')
  return html.replace(/_(WIDTH|DEPTH|HEIGHT|LEVELS)_/g,(_,key)=>String(values[key]))
}}
await build({root:'viewer',base:'./',publicDir:false,configFile:false,
  plugins:[htmlPlugin],build:{outDir:dist,emptyOutDir:true,assetsInlineLimit:0}})
await fs.writeFile(path.join(dist,'building.glb'),binary)
await fs.copyFile(path.join(base,'render/cover.jpg'),path.join(dist,'cover.jpg'))
await fs.copyFile(path.join(base,'plan-out/planta.png'),path.join(dist,'planta.png'))
await fs.copyFile('node_modules/three/LICENSE',path.join(dist,'THREE-LICENSE.txt'))

const notices = await Promise.all(['three','detect-gpu','lenis','webgl-constants','ktx-parse'].map(async name=>
  name+'\n'+await fs.readFile('node_modules/'+name+'/LICENSE','utf8')))
notices.push('Basis Universal / Apache-2.0\n'+await fs.readFile('licenses/basis_apache.txt','utf8'))
await fs.writeFile(path.join(dist,'NOTICES.txt'),notices.join('\n\n'))
if(outputs.includes('video')) await fs.writeFile(path.join(dist,'recorrido.mp4'),await clip(base))
