import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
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
  const hash=async name=>createHash('sha256').update(await fs.readFile(name)).digest('hex')
  const binary='assets/native/texture-synthesis'
  const sand='assets/coast_sand_01_diff_1k.jpg'
  if(await hash(binary)!=='c2f23fae086afd843082fb99a23312fbfbcc45985d058d10744ab0cc8eb25007'||
     await hash(sand)!=='58af2e40100f7f405703a86d593af64379f822c4786850def23ecfc921450d54')throw Error('Revisar textura y sintetizador')
  execFileSync(binary,['--no-progress','--tiling','-t','1','--in-size','128','--out-size','128',
    '--k-neighs','12','--m-rand','12','--out',path.join(out,'sand.png'),'generate',sand],{timeout:45000})
  const files={},outlines={}
  const units=await load('units.json')
  for(const u of units)outlines[u.n]=await data('masks/outline-'+u.n+'.svg','image/svg+xml')
  for(const f of ['mobile.glb','editable.glb','ground.glb','relief.glb','zones.ifc','materials.mtlx']){
    files[f]=await data(f,'application/octet-stream')
  }
  const inspection=await load('inspection.json')
  const walk=await load('walk.json')
  const ortho=walk.field?await data('survey/ortofoto.jpg','image/jpeg'):null
  files['huellas.dwg']=await data('huellas.dwg','application/octet-stream')
  if(walk.field){
    files['terreno.glb']=await data('survey/terreno.glb','application/octet-stream')
    files['color.sog']=await data('fit/color.sog','application/octet-stream')
  }
  const worker=await build({configFile:false,publicDir:false,build:{write:false,rollupOptions:{input:"node_modules/maplibre-gl/dist/maplibre-gl-worker.mjs",output:{format:"iife",inlineDynamicImports:true}}}})
  return {sand:await data('sand.png','image/png'),walk,ortho,inspection,atlas:walk.field?await data('parches.png','image/png'):null,font:await data('digits.ttf','font/ttf'),worker:worker.output.find(f=>f.type==="chunk").code,units,outlines,files,alt:await load('alternative.json'),sound:note(),
    palette:inspection.materials,free:(await load('geometry.json')).ground.free_m2}
}
