import {build} from "vite"
import fs from 'node:fs/promises'
import path from 'node:path'
function note(){
  const rate=22050,size=3600
  const wav=Buffer.alloc(44+size*2)
  wav.write('RIFF');wav.writeUInt32LE(wav.length-8,4);wav.write('WAVEfmt ',8)
  wav.writeUInt32LE(16,16);wav.writeUInt16LE(1,20);wav.writeUInt16LE(1,22)
  wav.writeUInt32LE(rate,24);wav.writeUInt32LE(rate*2,28);wav.writeUInt16LE(2,32)
  wav.writeUInt16LE(16,34);wav.write('data',36);wav.writeUInt32LE(size*2,40)
  for(let i=0;i<size;i++)wav.writeInt16LE(Math.round(22000*Math.sin(2*Math.PI*i*610/rate)*Math.sin(i/size*Math.PI)**2),44+i*2)
  return 'data:audio/wav;base64,'+wav.toString('base64')
}
export async function pack(out){
  const read=name=>fs.readFile(path.join(out,name))
  const load=async name=>JSON.parse(await read(name))
  const data=async (name,type)=>'data:'+type+';base64,'+(await read(name)).toString('base64')
  const files={},outlines={}
  const units=await load('units.json')
  for(const u of units)outlines[u.n]=await data('masks/outline-'+u.n+'.svg','image/svg+xml')
  for(const f of ['mobile.glb','editable.glb','ground.glb','relief.glb','zones.ifc','materials.mtlx']){
    files[f]=await data(f,'application/octet-stream')
  }
  const worker=await build({configFile:false,publicDir:false,build:{write:false,rollupOptions:{input:"node_modules/maplibre-gl/dist/maplibre-gl-worker.mjs",output:{format:"iife",inlineDynamicImports:true}}}})
  return {font:await data('digits.ttf','font/ttf'),worker:worker.output.find(f=>f.type==="chunk").code,units,outlines,files,alt:await load('alternative.json'),sound:note(),
    palette:(await load('light.json')).palette,free:(await load('geometry.json')).ground.free_m2}
}
