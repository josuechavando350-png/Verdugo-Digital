import {chromium} from 'playwright'
import validator from 'gltf-validator'
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {STLLoader} from 'three/addons/loaders/STLLoader.js'
import DxfParser from 'dxf-parser'
const out=path.resolve(process.argv[2])
const file=name=>path.join(out,name)
const validate=async b=>{
  const report=await validator.validateBytes(new Uint8Array(b))
  assert.equal(report.issues.numErrors,0,JSON.stringify(report.issues.messages.slice(0,4)))
  const json=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)).toString())
  return json
}
await validate(fs.readFileSync(file('pieza.glb')))
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
  args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try{
  const errors=[],network=[],downloads=[]
  const watch=p=>{
    p.on('pageerror',e=>{errors.push(e.message.slice(0,120));console.log(e.message.slice(0,160))})
    p.on('request',r=>{if(/^https?:/i.test(r.url()))network.push(r.resourceType())})
    p.setDefaultTimeout(26000)
  }
  const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
  watch(page)
  const tap=s=>page.locator(s).first().tap()
  async function grab(locator){
    const [dl]=await Promise.all([page.waitForEvent('download'),locator.tap()])
    downloads.push(dl.suggestedFilename())
    return fs.readFileSync(await dl.path())
  }
  await page.goto(pathToFileURL(file('Taller-3D.html')).href)
  await page.waitForFunction(()=>document.querySelector('#dimensions').textContent.length>0)
  assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth&&!!document.querySelector('canvas').getContext('webgl2')))
  await page.screenshot({path:file('movil.png')})
  await tap('#bowl')
  assert.equal(await page.inputValue('#height'),'17')
  await page.setInputFiles('#image',file('foto.png'))
  await page.waitForFunction(()=>document.querySelector('#title').textContent==='Pieza')
  await page.locator('#height').fill('67')
  const diameter=Number(await page.inputValue('#diameter'))
  assert(Math.abs(diameter-12.1)<1)
  await tap('[aria-label="Olivo"]')
  const get=ext=>grab(page.locator('[data-export="'+ext+'"]'))
  const glb=await validate(await get('glb'))
  const pos=glb.accessors[glb.meshes[0].primitives[0].attributes.POSITION]
  assert(Math.abs(pos.max[1]-pos.min[1]-.67)<1e-5)
  const raw=await get('stl')
  const stl=new STLLoader().parse(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength))
  stl.computeBoundingBox()
  assert(Math.abs(stl.boundingBox.max.z-stl.boundingBox.min.z-670)<.01)
  const drawing=new DxfParser().parseSync((await get('dxf')).toString())
  assert.equal(drawing.header.$INSUNITS,4)
  assert.equal(drawing.entities.length,128)
  assert.equal(Math.max(...drawing.entities.flatMap(e=>e.vertices.map(v=>v.y))),670)
  await tap('aside details:last-child summary')
  const config=await grab(page.locator('#save'))
  await tap('#sample')
  await page.setInputFiles('#config',{name:'prueba.json',mimeType:'application/json',buffer:config})
  await page.waitForFunction(()=>document.querySelector('#height').value==='67')
  await tap('#place')
  const f=page.frameLocator('#project')
  await page.waitForFunction(()=>document.querySelector('#notice').textContent.length>0)
  assert((await page.textContent('#notice')).includes('colocada'),await page.textContent('#notice'))
  const placed=Number(await page.getAttribute('#project','data-placed'))
  assert(placed>0)
  await f.locator('.journey canvas[data-garden]').waitFor()
  const units=await f.locator('[data-unit]').count()
  assert(units>0)
  await f.locator('#panel').tap()
  await f.locator('#state').selectOption('apartado')
  await f.locator('#price').fill('3265000')
  await f.locator('#commit').tap()
  await f.locator('#backup summary').tap()
  const edition=await grab(f.locator('#edition'))
  const temp=await browser.newPage({viewport:{width:360,height:780},offline:true})
  watch(temp)
  const copy=file('revision-temporal.html')
  fs.writeFileSync(copy,edition)
  await temp.goto(pathToFileURL(copy).href)
  await temp.waitForSelector('.pin')
  assert.equal((await temp.textContent('.price')).replace(/\D/g,''),'3265000')
  assert.equal((await temp.textContent('#status')).toLowerCase(),'apartado')
  const blob=await temp.evaluate(()=>window.INITIAL.extension.files['jardin.glb'].split(',')[1])
  const garden=await validate(Buffer.from(blob,'base64'))
  assert.equal(garden.nodes.filter(node=>node.name?.startsWith('Taller-')).length,placed)
  await temp.close()
  fs.unlinkSync(copy)
  await tap('#docs')
  for(const b of await page.locator('[data-file]').all()){
    const name=await b.getAttribute('data-file')
    assert((await grab(b)).equals(fs.readFileSync(file(name))))
  }
  await page.setViewportSize({width:1340,height:840})
  await tap('#edit')
  await tap('#sample')
  await page.screenshot({path:file('escritorio.png')})
  assert.deepEqual(network,[])
  assert.deepEqual(errors,[])
  fs.writeFileSync(file('control.json'),JSON.stringify({errors,network,downloads,placed,units,
    offline:true,photo:true,restored:true,portable:true,glb_m:.67,stl_mm:670,dxf_mm:670},null,2))
}finally{await browser.close()}
