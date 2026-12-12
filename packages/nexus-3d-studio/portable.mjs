import {clip} from './clip.mjs'
// A single offline file for the operator. No server, external URLs or deployment.
import {build} from 'vite'
import fs from 'node:fs/promises'
import path from 'node:path'
const [base,output]=process.argv.slice(2)
const site=path.join(base,'web/site')
const bundle=await build({root:'viewer',publicDir:false,configFile:false,build:{
  write:false, assetsInlineLimit:1100000, modulePreload:false,rollupOptions:{output:{inlineDynamicImports:true}}}})
const code=bundle.output.find(a=>a.type==='chunk').code
const data=async(name,mime)=>'data:'+mime+';base64,'+(await fs.readFile(path.join(site,name))).toString('base64')
const model=await data('building.glb','model/gltf-binary')
const plan=await data('planta.png','image/png')
const image=await data('cover.jpg','image/jpeg')
const license=await fs.readFile(path.join(site,'NOTICES.txt'),'utf8')
let html=(await fs.readFile(path.join(site,'index.html'),'utf8'))
 .replace(/<script [^>]*src="[^"]+"[^>]*><\/script>/g,'')
 .replaceAll('./cover.jpg',image)
 .replaceAll('./building.glb','#')
if(process.argv.includes('--video') || html.includes('data-video=')) {
 const web=JSON.parse(await fs.readFile(path.join(base,'web/manifest.json'),'utf8'))
 const video=JSON.parse(await fs.readFile(path.join(base,'video/manifest.json'),'utf8'))
 if(web.inputs.scene!==video.inputs.scene) throw Error('Se mezclaron dos escenas')
 const data=(await clip(base)).toString('base64')
 html=html.replace(/<body(?: data-video="[^"]*")?>/,'<body data-video="data:video/mp4;base64,'+data+'">')
}
const script=code.replaceAll('./planta.png',plan).replaceAll(/["']\.\/building\.glb["']/g,'asset')
 .replaceAll('</script','<\\/script')
const inline='<script type="module">const asset="'+model+'";document.getElementById("download").href=asset;'+script+'</script>'
html=html.replace('</body>',()=>inline+'<!-- '+license+' --></body>')
await fs.writeFile(output,html)
