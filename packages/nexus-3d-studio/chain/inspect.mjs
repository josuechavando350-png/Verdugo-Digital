import fs from 'node:fs'
import assert from 'node:assert/strict'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
const [out,viewer,editor]=process.argv.slice(2)
const load=(dir,name)=>import(pathToFileURL(path.join(dir,'src',name)).href)
const read=name=>fs.readFileSync(path.join(out,name))
const get=name=>JSON.parse(read(name))
const {findEntryByFocus,findEntryByKey}=await load(viewer,'logic/scene_tree_lookup.js')
const {canonicalPropName}=await load(viewer,'logic/material_naming.js')
const glb=read('mobile.glb')
const model=JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)))
function node(i,key){
  const focus=model.nodes[i]
  return {key,focus,children:(focus.children??[]).map((j,pos)=>node(j,key+'.'+pos))}
}
const tree=model.scenes[model.scene??0].nodes.map((n,i)=>node(n,String(i)))
const materials=get('light.json').palette.map(color=>{
  const material=model.materials.findIndex(m=>m.name===color.name)
  assert(material>=0)
  const owners=model.nodes.filter(obj=>model.meshes[obj.mesh]?.primitives.some(p=>p.material===material))
  assert(owners.length)
  const keys=owners.map(obj=>{
    const {entry}=findEntryByFocus(tree,obj)
    assert.equal(findEntryByKey(tree,entry.key).entry.focus,obj)
    return entry.key
  })
  const properties=Object.keys(model.materials[material].pbrMetallicRoughness??{}).map(canonicalPropName)
  return {...color,keys,properties}
})
const shell=get('shell.json')
assert.equal(shell.boundaries+shell.nonmanifold,0)
const result={materials,dimensions:shell.mm,scale:shell.scale,triangles:shell.triangles}
if(fs.existsSync(path.join(out,'reference.json'))){
  const {histogramStats,mergeBins}=await load(editor,'histogram-stats.ts')
  const quality=get('survey/quality.json')
  const bytes=read('fit/color.ply'),marker=Buffer.from('end_header\n')
  const start=bytes.indexOf(marker)+marker.length
  assert(start>marker.length)
  const count=(bytes.length-start)/68
  assert.equal(count,quality.mesh.splats)
  const [bottom,top]=quality.elevation_range_m
  const bins=new Uint32Array(256)
  assert(top>bottom)
  for(let i=0;i<count;i++){
    const z=bytes.readFloatLE(start+i*68+4)
    assert(z>=bottom-.0001&&z<=top+.0001)
    bins[Math.min(255,Math.max(0,Math.floor((z-bottom)*256/(top-bottom))))]++
  }
  const stats=histogramStats(bins,bottom,top)
  assert.equal(stats.count,count)
  result.splats={...stats,bins:mergeBins(bins,32)}
}
fs.writeFileSync(path.join(out,'inspection.json'),JSON.stringify(result,null,2))

// Export the actual Blender poses on the textured model, then read them back for the browser.
import {NodeIO} from '@gltf-transform/core'
import {KHRTextureBasisu} from '@gltf-transform/extensions'
import validator from 'gltf-validator'
const io=new NodeIO().registerExtensions([KHRTextureBasisu])
const doc=await io.readBinary(new Uint8Array(glb))
const poses=get('keyframes.json')
const shot=doc.createCamera('Fachadas').setType('perspective').setYFov(42*Math.PI/180).setZNear(.1).setZFar(600)
const camera=doc.createNode('Recorrido').setCamera(shot).setTranslation(poses[0].position).setRotation(poses[0].rotation)
doc.getRoot().listScenes()[0].addChild(camera)
const animation=doc.createAnimation('Fachadas')
const attribute=(type,values)=>doc.createAccessor().setType(type).setArray(new Float32Array(values)).setBuffer(doc.getRoot().listBuffers()[0])
const samples=poses.length===1?[...poses,...poses]:poses
const times=attribute('SCALAR',samples.map((_,i)=>i))
for(const [target,prop,type] of [['translation','position','VEC3'],['rotation','rotation','VEC4']]){
  const sampler=doc.createAnimationSampler().setInput(times).setInterpolation('LINEAR')
    .setOutput(attribute(type,samples.flatMap(pose=>pose[prop])))
  animation.addSampler(sampler).addChannel(doc.createAnimationChannel().setSampler(sampler).setTargetNode(camera).setTargetPath(target))
}
const tour=await io.writeBinary(doc)
const audit=await validator.validateBytes(tour)
assert.equal(audit.issues.numErrors,0)
fs.writeFileSync(path.join(out,'recorrido.glb'),tour)
const reopened=await io.read(path.join(out,'recorrido.glb'))
const channels=reopened.getRoot().listAnimations()[0].listChannels()
const track=name=>channels.find(c=>c.getTargetPath()===name).getSampler().getOutput()
const positions=track('translation'),rotations=track('rotation')
const stops=poses.map(({n},i)=>({n,position:positions.getElement(i,[]),rotation:rotations.getElement(i,[])}))
assert.deepEqual(stops,poses)
fs.writeFileSync(path.join(out,'camera.json'),JSON.stringify({stops,errors:audit.issues.numErrors,tracks:channels.length},null,2))
