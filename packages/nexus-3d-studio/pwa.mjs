// Build an isolated installable copy. No hosting or deployment.
import fs from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {build} from 'vite'
import path from 'node:path'
const [file,dir]=process.argv.slice(2)
const icons=[192,512].map(size=>({src:'./icon-'+size+'.png',type:'image/png',sizes:size+'x'+size}))
const manifest={name:'Nexus 3D Studio',short_name:'Nexus 3D',start_url:'./index.html',scope:'./',
 display:'standalone',background_color:'#f6f4ed',theme_color:'#183c3b',icons}
const head='<link rel="manifest" href="./app.webmanifest">'
const register='<script>if(location.protocol!=="file:"&&"serviceWorker" in navigator)navigator.serviceWorker.register("./sw.js",{scope:"./"})</script>'
const html=(await fs.readFile(file,'utf8')).replace('</head>',head+'</head>').replace('</body>',register+'</body>')
await fs.writeFile(path.join(dir,'index.html'),html)
await fs.writeFile(path.join(dir,'app.webmanifest'),JSON.stringify(manifest))
const files=[]
for(const name of ['index.html','app.webmanifest',...icons.map(x=>x.src.slice(2))]){
 const content=await fs.readFile(path.join(dir,name))
 files.push({url:'./'+name,revision:createHash('sha256').update(content).digest('hex')})
}
const result=await build({configFile:false,publicDir:false,define:{FILES:JSON.stringify(files)},build:{
 write:false,rollupOptions:{input:'design/worker.ts',output:{format:'iife',inlineDynamicImports:true}}}})
const notices=await fs.readFile('node_modules/workbox-precaching/LICENSE','utf8')
await fs.writeFile(path.join(dir,'sw.js'),'/*! Workbox\n'+notices+'*/\n'+result.output.find(f=>f.type==='chunk').code)
