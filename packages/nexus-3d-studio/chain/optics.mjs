import {PhysicalCamera} from 'three-gpu-pathtracer'
import {MeshBVH} from 'three-mesh-bvh'
import {BufferGeometry,BufferAttribute,Vector3,Ray,DoubleSide} from 'three'
import DxfParser from 'dxf-parser'
import polylabel from 'polylabel'
import {MeshoptEncoder} from 'meshoptimizer'
import {NodeIO} from '@gltf-transform/core'
import {KHRTextureBasisu} from '@gltf-transform/extensions'
import {weld,dedup,prune,reorder} from '@gltf-transform/functions'
import {surfaceMaps} from '../surfaces.mjs'
import validator from 'gltf-validator'
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'

export async function prepare(base,out){
  const source=name=>fs.readFileSync(path.join(base,name))
  const site=JSON.parse(source('site.json'))
  const cfg=JSON.parse(source('visual.json'))
  const fixed=JSON.parse(fs.readFileSync('scene.yaml')).materials
  assert.deepEqual(cfg.materials,fixed)
  const io=new NodeIO().registerExtensions([KHRTextureBasisu])
  const doc=await io.read(path.join(base,'master.glb'))
  const blocks=doc.getRoot().listMeshes().map(m=>m.listPrimitives()[0].getAttribute('POSITION').getArray())
  const xyz=new Float32Array(blocks.reduce((sum,b)=>sum+b.length,0))
  let start=0
  for(const block of blocks){xyz.set(block,start);start+=block.length}
  const g=new BufferGeometry().setAttribute('position',new BufferAttribute(xyz,3))
  const tree=new MeshBVH(g)
  const camera=new PhysicalCamera(50,16/9,.01,2000)
  const toWeb=([x,y,z])=>new Vector3(x,z,-y)
  camera.position.copy(toWeb(cfg.camera.position))
  camera.lookAt(toWeb(cfg.camera.aim))
  camera.filmGauge=36
  camera.setFocalLength(cfg.camera.lens_mm)
  camera.fStop=8
  camera.updateMatrixWorld()
  const pins=JSON.parse(source('pins.json'))
  const plan=new DxfParser().parseSync(source('conjunto.dxf').toString())
  const units=plan.entities.filter(e=>e.type==='LWPOLYLINE'&&e.layer==='MODULOS')
  assert.equal(units.length,site.condos.length)
  const labels=units.map((e,i)=>{
    const u=site.condos[i],poly=e.vertices.map(v=>[v.x,v.y])
    const [x,y]=polylabel([poly],.01)
    assert(x>u.x[0]&&x<u.x[1]&&y>u.y[0]&&y<u.y[1])
    const top=toWeb([(u.x[0]+u.x[1])/2,u.terraza_desde,site.niveles*site.altura_nivel])
    const pin=top.clone().project(camera)
    const [a,b]=pins[u.n]
    assert(Math.abs((pin.x+1)/2-a)<.0001 && Math.abs((1-pin.y)/2-b)<.0001)
    const target=toWeb([x,y,site.altura_nivel*site.niveles*.65])
    const ray=new Ray(camera.position,target.sub(camera.position).normalize())
    const surface=tree.raycastFirst(ray,DoubleSide)
    assert(surface && surface.distance>0)
    camera.focusDistance=surface.distance
    return {n:u.n,xy:[x,y],focus_m:camera.focusDistance,fStop:camera.fStop,aperture_mm:camera.bokehSize}
  })
  await MeshoptEncoder.ready
  await surfaceMaps(doc,fixed)
  await doc.transform(weld(),dedup(),prune(),reorder({encoder:MeshoptEncoder,target:'size'}))
  const binary=await io.writeBinary(doc)
  const report=await validator.validateBytes(binary)
  assert.equal(report.issues.numErrors,0)
  assert.equal(doc.getRoot().listTextures().length,3)
  fs.writeFileSync(path.join(out,'mobile.glb'),binary)
  fs.writeFileSync(path.join(out,'focus.json'),JSON.stringify(labels,null,2))
  return {labels:labels.length,compressedTextures:3,bytes:binary.length}
}
