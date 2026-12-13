import {build} from 'vite'
import fs from 'node:fs/promises'
import path from 'node:path'
import {createHash} from 'node:crypto'
const [type,output,source,folder,extension,upgrade]=process.argv.slice(2)
if(!['design','estate'].includes(type))throw Error('Tipo de taller inválido')
const read=name=>fs.readFile(name,'utf8')
const parse=async name=>JSON.parse(await read(name))
const hash=raw=>createHash('sha256').update(raw).digest('hex')
const manifest=await parse('assets.json')
const scans={}
if(!upgrade)for(const key of ['stucco','timber','rock']){
  const name=(await parse('scene.yaml')).materials[key]+'_diff_1k.jpg'
  const bytes=await fs.readFile('assets/'+name)
  if(hash(bytes)!==manifest.find(f=>f.name===name).sha256)throw Error('Textura modificada')
  scans[key]='data:image/jpeg;base64,'+bytes.toString('base64')
}
const studio=type==='design'
const initial=studio?await parse('patio.yaml'):{
  project:await parse(source),pins:await parse(path.join(folder,'pins.json')),solids:await parse(path.join(folder,'parts.json')),audit:await parse(path.join(folder,'audit.json')),
  cover:'data:image/jpeg;base64,'+(await fs.readFile(path.join(folder,'cover.jpg'))).toString('base64'),
  depth:await parse(path.join(folder,'depth/manifest.json')),
  depthImage:'data:image/png;base64,'+(await fs.readFile(path.join(folder,'depth/profundidad.png'))).toString('base64')}
if(upgrade)await (await import('./plus/bundle.mjs')).upgrade(folder,extension,path.dirname(output),initial,scans)
else if(extension)initial.extension=await (await import('./chain/pack.mjs')).pack(extension)
const bundle=await build({resolve:{alias:extension?[{find:'./extras',replacement:path.resolve('chain/browser.tsx')}]:[]},root:'.',configFile:false,publicDir:false,esbuild:{jsxFactory:'h',jsxFragment:'Fragment'},build:{
  write:false,assetsInlineLimit:5000000,modulePreload:false,rollupOptions:{input:studio?'design/studio.ts':'estate/app.tsx',output:{inlineDynamicImports:true}}}})
const code=bundle.output.find(f=>f.type==='chunk').code.replaceAll('</script','<\\/script')
const names=['three','earcut',...(studio?['polylabel','tinyqueue','dxf-parser','loglevel']:['preact'])]
const notices=await Promise.all(names.map(async name=>name+'\n'+await read('node_modules/'+name+(name==='loglevel'?'/LICENSE-MIT':'/LICENSE'))))
if(extension)for(const name of ['lenis/LICENSE','@sparkjsdev/spark/LICENSE','openseadragon/LICENSE.txt','maplibre-gl/LICENSE.txt','lil-gui/LICENSE.md','postprocessing/LICENSE.md','howler/LICENSE.md','detect-gpu/LICENSE','webgl-constants/LICENSE','troika-three-text/LICENSE','troika-three-utils/LICENSE','troika-worker-utils/LICENSE']){
  notices.push(name+'\n'+await read('node_modules/'+name))
}
const css=extension?await read('chain/browser.css'):''
const html=(await read(type+'/index.html')).replace('</style>',()=>css+'</style>').replace('__SCANS__',()=>JSON.stringify(scans))
  .replace('__TEMPLATE__',()=>JSON.stringify(initial).replaceAll('<','\\u003c'))
  .replace('</body>',()=>'<script type="module" id="studio-code">'+code+'</script><!-- Poly Haven CC0\n'+notices.join('\n').replaceAll('-->','-- >')+' --></body>')
await fs.writeFile(output,html)
