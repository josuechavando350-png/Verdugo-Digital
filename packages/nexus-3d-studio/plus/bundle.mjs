import fs from 'node:fs/promises'
import path from 'node:path'
import assert from 'node:assert/strict'
import validator from 'gltf-validator'

export async function upgrade(folder,chain,out,initial,scans){
  const get=async name=>JSON.parse(await fs.readFile(path.join(out,name+'.json'),'utf8'))
  const html=await fs.readFile(path.join(chain,'studio.html'),'utf8')
  const data=html.split('<script>window.SCANS=')[1].split('</script>')[0].split(';window.INITIAL=')
  assert.equal(data.length,2)
  const original=JSON.parse(data[1])
  for(const key of ['project','pins','solids','cover','depth','depthImage','audit'])
    assert.deepEqual(original[key],initial[key],key+' no corresponde al proyecto')
  Object.assign(scans,JSON.parse(data[0]))
  const lab=initial.extension=original.extension
  const report=await validator.validateBytes(new Uint8Array(await fs.readFile(path.join(out,'jardin.glb'))))
  assert.equal(report.issues.numErrors,0,JSON.stringify(report.issues.messages.slice(0,2)))
  const plus=lab.plus={errors:report.issues.numErrors,warnings:report.issues.numWarnings}
  for(const file of ['garden','sun','track','matte','motion','ids',...(lab.walk.field?['cloud','retopo']:[])])
    plus[file]=await get(file)
  assert.deepEqual(plus.track.order,lab.walk.stops.map(u=>u.n))
  assert.deepEqual(lab.walk,JSON.parse(await fs.readFile(path.join(chain,'walk.json'))))
  for(const name of ['recorte.png','jardin.glb','espacios.ids',...(lab.walk.field?['nube.las','terreno.obj']:[])]){
    const mime=name.endsWith('.png')?'image/png':'application/octet-stream'
    lab.files[name]='data:'+mime+';base64,'+(await fs.readFile(path.join(out,name))).toString('base64')
  }
  await fs.writeFile(path.join(out,'gltf.json'),JSON.stringify({errors:plus.errors,warnings:plus.warnings}))
}
