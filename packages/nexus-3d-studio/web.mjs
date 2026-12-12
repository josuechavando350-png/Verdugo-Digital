import fs from 'node:fs/promises'
import path from 'node:path'
import {NodeIO} from '@gltf-transform/core'
import {weld, dedup, prune, reorder} from '@gltf-transform/functions'
import {MeshoptEncoder} from 'meshoptimizer'
import {build} from 'vite'
import validator from 'gltf-validator'
const [source,base,out] = process.argv.slice(2)
const {building:b}=JSON.parse(await fs.readFile(source,'utf8'))
const dist=path.resolve(out,'site')
await MeshoptEncoder.ready
const io=new NodeIO()
const doc=await io.read(path.join(base,'scene/sun.glb'))
await doc.transform(weld(),dedup(),prune(),reorder({encoder: MeshoptEncoder,target:'size'}))
const binary=await io.writeBinary(doc)
const report=await validator.validateBytes(binary,{maxIssues:0,uri:'building.glb'})
if(report.issues.numErrors || binary.length>15000000) throw Error(JSON.stringify(report.issues))
await fs.writeFile(path.join(out,'validator.json'),JSON.stringify(report,null,2))
const values={LEVELS:b.levels,WIDTH:b.width.toFixed(3),DEPTH:b.depth.toFixed(3),HEIGHT:(b.levels*b.storey+.42).toFixed(3)}
const htmlPlugin={name:'scene',transformIndexHtml(html){
  return html.replace(/_(WIDTH|DEPTH|HEIGHT|LEVELS)_/g,(_,key)=>String(values[key]))
}}
await build({root:'viewer',base:'./',publicDir:false,configFile:false,
  plugins:[htmlPlugin],build:{outDir:dist,emptyOutDir:true,assetsInlineLimit:0}})
await fs.writeFile(path.join(dist,'building.glb'),binary)
await fs.copyFile(path.join(base,'render/cover.jpg'),path.join(dist,'cover.jpg'))
await fs.copyFile(path.join(base,'plan-out/planta.png'),path.join(dist,'planta.png'))
await fs.copyFile('node_modules/three/LICENSE',path.join(dist,'THREE-LICENSE.txt'))
