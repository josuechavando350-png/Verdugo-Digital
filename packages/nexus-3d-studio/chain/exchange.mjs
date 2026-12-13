import {prepare} from "./optics.mjs"
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import vtkSTLReader from '@kitware/vtk.js/IO/Geometry/STLReader.js'
import {NodeIO} from '@gltf-transform/core'
import {KHRDracoMeshCompression} from '@gltf-transform/extensions'
import {draco} from '@gltf-transform/functions'
import draco3d from 'draco3d'
import validator from 'gltf-validator'
import {optimize} from 'svgo'
import {PDFDocument} from 'pdf-lib'
import {getDocument} from 'pdfjs-dist/legacy/build/pdf.mjs'
import RAPIER from '@dimforge/rapier3d-compat'
import Jolt from 'jolt-physics'
const require=createRequire(import.meta.url)
const {IfcAPI,IFCSPACE}=require('web-ifc')
const {TilesetJsonCreator}=require('3d-tiles-tools')
const {Validators}=require('3d-tiles-validator')
const {Cartesian3,BoundingSphere}=require('cesium')
const [base,out]=process.argv.slice(2).map(p=>path.resolve(p))
const read=(file,dir=out)=>fs.readFileSync(path.join(dir,file))
const json=(file,dir)=>JSON.parse(read(file,dir))
const save=(name,data)=>fs.writeFileSync(path.join(out,name),data)
const stats={}
const zones=json('zones.json'),layout=json('layout.json')

async function model(){
  const api=new IfcAPI()
  await api.Init()
  const id=api.OpenModel(new Uint8Array(read('zones.ifc')))
  const items=api.GetLineIDsWithType(id,IFCSPACE)
  const rooms=[]
  for(let j=0;j<items.size();j++){
    const line=api.GetLine(id,items.get(j))
    assert(line.Representation)
    rooms.push(line.Name.value)
  }
  assert.deepEqual(rooms.sort(),zones.map(z=>z.id).sort())
  stats.rooms=rooms.length
  api.CloseModel(id)
  const stl=vtkSTLReader.newInstance()
  const raw=new Uint8Array(read('inspection.stl'))
  stl.parseAsArrayBuffer(raw.buffer)
  const mesh=stl.getOutputData()
  stats.triangles=mesh.getNumberOfPolys()
  assert.equal(stats.triangles,json('geometry.json').triangles)
  const points=mesh.getPoints().getData()
  const sphere=BoundingSphere.fromVertices(points)
  stats.enclosingRadius=sphere.radius
  for(let i=0;i<points.length;i+=3){
    assert(Cartesian3.distance(Cartesian3.fromArray(points,i),sphere.center)<=sphere.radius+1e-4)
  }
  const tileset=await TilesetJsonCreator.createTilesetFromContents(out,['editable.glb','ground.glb'])
  save('tileset.json',JSON.stringify(tileset,null,2))
  const check=await Validators.validateTilesetFile(path.join(out,'tileset.json'))
  stats.tiles={errors:check.numErrors,warnings:check.numWarnings}
  if(check.numErrors)throw Error(JSON.stringify(check.issues).slice(0,1000))
  const io=new NodeIO().registerExtensions([KHRDracoMeshCompression]).registerDependencies({
    'draco3d.encoder':await draco3d.createEncoderModule(),
    'draco3d.decoder':await draco3d.createDecoderModule()})
  const doc=await io.read(path.join(base,'depth/relieve.glb'))
  const count=d=>d.getRoot().listMeshes().flatMap(m=>m.listPrimitives()).reduce((a,p)=>a+p.getIndices().getCount()/3,0)
  const original=count(doc)
  await doc.transform(draco({quantizePosition:15}))
  await io.write(path.join(out,'relief.glb'),doc)
  assert.equal(count(await io.read(path.join(out,'relief.glb'))),original)
  stats.relief={triangles:original,before:read('depth/relieve.glb',base).length,after:read('relief.glb').length}
  stats.glbErrors=0
  for(const name of ['editable.glb','ground.glb','relief.glb']){
    const result=await validator.validateBytes(new Uint8Array(read(name)))
    stats.glbErrors+=result.issues.numErrors
    if(result.issues.numErrors)throw Error(JSON.stringify(result.issues.messages).slice(0,480))
  }
}
async function simulation(){
  await RAPIER.init()
  const world=new RAPIER.World({x:0,y:-9.81,z:0})
  const J=await Jolt()
  const dims=new J.Vec3(.25,.225,.25)
  const shape=new J.BoxShape(dims,.001)
  const volume=shape.GetVolume()
  assert(Math.abs(volume-.1125)<.001)
  J.destroy(shape);J.destroy(dims)
  const seats=layout.units.flatMap(u=>u.seats)
  for(const [x,y] of seats){
    world.createCollider(RAPIER.ColliderDesc.cuboid(.25,.225,.25).setTranslation(x,.225,-y))
  }
  world.step()
  for(const [x,y] of seats){
    const hit=world.castRay(new RAPIER.Ray({x,y:1.5,z:-y},{x:0,y:-1,z:0}),2,true)
    assert(hit && Math.abs(hit.timeOfImpact-1.05)<.0001)
  }
  stats.objects={hits:seats.length,volume:volume*seats.length}
  world.free()
}
async function documents(){
  const book=await PDFDocument.load(read('fichas.pdf',base))
  stats.cards=0
  for(const [i,u] of layout.units.entries()){
    const single=await PDFDocument.create()
    const [page]=await single.copyPages(book,[i+1])
    single.addPage(page)
    const bytes=await single.save()
    save('condo-'+u.n+'.pdf',bytes)
    const task=getDocument({data:bytes.slice(),isEvalSupported:false,useSystemFonts:true,disableFontFace:true})
    const pdf=await task.promise
    const body=await (await pdf.getPage(1)).getTextContent()
    const text=body.items.map(s=>s.str).join('').replace(/\s/g,'')
    assert(text.includes('Condo'+String(u.n).padStart(2,'0')))
    await task.destroy()
    const svg=optimize(read('masks/mask-'+u.n+'.svg').toString(),{multipass:true}).data
    assert(svg.includes('<path') && !/<script|href=|onload=/i.test(svg))
    save('masks/outline-'+u.n+'.svg',svg)
    stats.cards++
  }
}
for(const step of [model,simulation,documents]){
  console.log(step.name)
  await step()
}
stats.optics=await prepare(base,out)
save('exchange.json',JSON.stringify(stats,null,2))
