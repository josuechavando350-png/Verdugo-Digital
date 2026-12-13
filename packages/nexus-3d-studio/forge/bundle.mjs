// One program and one project state. Reuse the exact assets from the verified study.
import path from 'node:path'
import fs from 'node:fs'
import {build} from 'vite'
import assert from 'node:assert/strict'
const [out,plus]=process.argv.slice(2)
const text=file=>fs.readFileSync(file,'utf8')
const input=name=>JSON.parse(text(path.join(out,name+'.json')))
const study=text(path.join(plus,'studio.html'))
const [scans,initial]=study.split('<script>window.SCANS=')[1].split('</script>')[0].split(';window.INITIAL=').map(JSON.parse)
const credits=study.slice(study.lastIndexOf('<!-- Poly Haven'),study.lastIndexOf('--></body>'))
assert(credits.includes('three')&&initial.extension.plus.garden.instances>0)
const cover=initial.cover
assert(/^data:image[/]jpeg;base64,[a-zA-Z0-9+/=]+$/.test(cover))
delete initial.cover
const data={scans,initial,profile:input('perfil'),paints:input('acabados'),mesh:input('malla'),zones:input('zonas'),
  placements:{},draft:null,garden:initial.extension.plus.garden,files:{}}
const estate=path.resolve(plus,'../estate')
for(const [file,type] of Object.entries({'foto.png':'image/png','estereo.jpg':'image/jpeg','revision.png':'image/png',
  'giro.mp4':'video/mp4','pieza.glb':'model/gltf-binary','ceramica.filamat':'application/octet-stream',
  'planta.pdf':'application/pdf','conjunto.dxf':'application/dxf','master.glb':'model/gltf-binary'})){
  const dir=['planta.pdf','conjunto.dxf','master.glb'].includes(file)?estate:out
  data.files[file]='data:'+type+';base64,'+fs.readFileSync(path.join(dir,file)).toString('base64')
}
const bundle=await build({configFile:false,publicDir:false,logLevel:'error',
  resolve:{alias:[{find:'./extras',replacement:path.resolve('chain/browser.tsx')}]},
  esbuild:{jsxFactory:'h',jsxFragment:'Fragment'},build:{write:false,assetsInlineLimit:5000000,modulePreload:false,
  rollupOptions:{input:'forge/editor.mjs',output:{inlineDynamicImports:true}}}})
const js=bundle.output.find(v=>v.type==='chunk').code
assert(js)
const html=text('forge/index.html')
 .replace('__COVER__',()=>cover)
 .replace('__ESTATE__',()=>study.split('<style>')[1].split('</style>')[0])
 .replace('__CREDITS__',()=>credits.slice(4).replaceAll('-->','-- >'))
 .replace('__CODE__',()=>js.replaceAll('</script','<\\/script'))
 .replace('__DATA__',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
fs.writeFileSync(path.join(out,'Verdugo-3D.html'),html)
