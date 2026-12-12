import {build} from 'vite'
import fs from 'node:fs/promises'
import path from 'node:path'
import {createHash} from 'node:crypto'
const [root,survey,output,fit]=process.argv.slice(2)
const sha=raw=>createHash('sha256').update(raw).digest('hex')
const meta=JSON.parse(await fs.readFile(path.join(survey,'manifest.json'),'utf8'))
const building=await fs.readFile(path.join(root,'web/site/building.glb'))
if(sha(building)!==meta.inputs.building)throw Error('El GLB no corresponde al levantamiento')
const load=async name=>{
  const raw=await fs.readFile(path.join(survey,name))
  if(sha(raw)!==meta.sha256[name])throw Error('Entrada alterada: '+name)
  return raw
}
const files={building:building.toString('base64'),terrain:(await load('terreno.glb')).toString('base64'),
  ortho:(await load('ortofoto.jpg')).toString('base64'),sog:(await load('terreno.sog')).toString('base64'),
  quality:JSON.parse(await load('quality.json'))}
if(fit){
  const trained=JSON.parse(await fs.readFile(path.join(fit,'manifest.json'),'utf8'))
  const colors=await fs.readFile(path.join(fit,'color.sog'))
  const metrics=await fs.readFile(path.join(fit,'metrics.json'))
  if(trained.inputs.survey!==sha(await fs.readFile(path.join(survey,'manifest.json'))) ||
    trained.sha256['color.sog']!==sha(colors) || trained.sha256['metrics.json']!==sha(metrics) ||
    JSON.parse(metrics).accepted!==true) throw Error('Ajuste de color no validado')
  files.sog=colors.toString('base64')
  files.colorFit=true
}
const bundle=await build({root:'.',configFile:false,publicDir:false,build:{write:false,
  assetsInlineLimit:5000000,modulePreload:false,rollupOptions:{input:'field/terrain.ts',output:{inlineDynamicImports:true}}}})
const code=bundle.output.find(f=>f.type==='chunk').code.replaceAll('</script','<\\/script')
const notices=await Promise.all([path.join(root,'web/site/NOTICES.txt'),'node_modules/@sparkjsdev/spark/LICENSE',
    'node_modules/three-mesh-bvh/LICENSE'].map(file=>fs.readFile(file,'utf8')))
const html=(await fs.readFile('field/index.html','utf8')).replace('__FILES__',()=>JSON.stringify(files).replaceAll('<','\\u003c'))
 .replace('</html>',()=>'<script type="module">'+code+'</script><!-- '+notices.join('\n')+' --></html>')
await fs.writeFile(output,html)
