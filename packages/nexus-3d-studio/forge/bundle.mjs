import path from 'node:path'
import fs from 'node:fs'
import {build} from 'vite'
import assert from 'node:assert/strict'
const [out,plus]=process.argv.slice(2)
const text=file=>fs.readFileSync(file,'utf8')
const input=name=>JSON.parse(text(path.join(out,name+'.json')))
const data={profile:input('perfil'),paints:input('acabados'),mesh:input('malla'),zones:input('zonas'),
  garden:JSON.parse(text(path.join(plus,'garden.json'))),files:{}}
for(const [file,type] of Object.entries({'foto.png':'image/png','estereo.jpg':'image/jpeg','revision.png':'image/png',
  'giro.mp4':'video/mp4','pieza.glb':'model/gltf-binary','ceramica.filamat':'application/octet-stream'})){
  data.files[file]='data:'+type+';base64,'+fs.readFileSync(path.join(out,file)).toString('base64')
}
data.html=fs.readFileSync(path.join(plus,'studio.html')).toString('base64')
const bundle=await build({configFile:false,publicDir:false,logLevel:'error',build:{write:false,
  rollupOptions:{input:'forge/editor.mjs',output:{inlineDynamicImports:true}}}})
const js=bundle.output.find(v=>v.type==='chunk').code
assert(js)
const html=text('forge/index.html').replace('__CODE__',()=>js.replaceAll('</script','<\\/script'))
 .replace('__DATA__',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
fs.writeFileSync(path.join(out,'Taller-3D.html'),html+'\n<!-- three.js\n'+text('node_modules/three/LICENSE').replaceAll('-->','-- >')+' -->')
