import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs/promises'
import assert from 'node:assert/strict'
import validator from 'gltf-validator'
const [file,target]=process.argv.slice(2)
await fs.mkdir(target,{recursive:true})
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
 args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try{
 const errors=[]
 const p=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
 p.on('pageerror',e=>{console.error(e.message);errors.push(e.message)})
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,210))})
 p.setDefaultTimeout(18000)
 await p.goto(pathToFileURL(file).href)
 const find=s=>p.locator(s)
 await find('#area').getByText('229.63 m²').waitFor()
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390)
 await p.screenshot({path:target+'/taller.png'})
 await find('button[data-preset="En L"]').tap()
 await find('#width').fill('24')
 await find('#width').press('Tab')
 await find('#undo').tap()
 assert.equal(await find('#width').inputValue(),'23')
 await find('#redo').tap()
 assert.equal(await find('#width').inputValue(),'24')
 await find('#plan').tap()
 assert.equal(await find('#area').textContent(),'225.79 m²')
 await p.screenshot({path:target+'/plan.png'})
 await find('#volume').tap()
 const sizes={}
 for(const kind of ['dxf','glb','yaml','svg','stl','png']){
   await find('#export').tap()
   const [d]=await Promise.all([p.waitForEvent('download'),find('[data-format='+kind+']').tap()])
   const name=target+'/check.'+kind
   await d.saveAs(name)
   sizes[kind]=(await fs.stat(name)).size
   assert.ok(sizes[kind]>200)
 }
 const glb=await validator.validateBytes(await fs.readFile(target+'/check.glb'))
 assert.equal(glb.issues.numErrors,0)
 assert.ok(sizes.glb<15000000)
 await find('[data-preset="Barra"]').tap()
 for(const ext of ['dxf','yaml']){
   await find('#file').setInputFiles(target+'/check.'+ext)
   await find('#review').waitFor({timeout:3000}).catch(async e=>{console.error(await find('#notice').textContent());throw e})
   assert.equal(await find('#area').textContent(),'288.00 m²')
   await find('#cancel').tap()
   assert.equal(await find('#area').textContent(),'288.00 m²')
   await find('#file').setInputFiles(target+'/check.'+ext)
   await find('#apply').tap()
   assert.equal(await find('#area').textContent(),'225.79 m²')
   await find('[data-preset="Barra"]').tap()
 }
 await find('#file').setInputFiles('out/patio/plan-out/planta.dxf')
 await find('#apply').tap()
 assert.equal(await find('#area').textContent(),'229.63 m²')
 assert.deepEqual(errors,[])
 const result={offline:true,manual_review:true,sizes,glbErrors:glb.issues.numErrors,glbWarnings:glb.issues.numWarnings,errors}
 await fs.writeFile(target+'/taller.json',JSON.stringify(result,null,2))
 console.log(result)
}finally{await browser.close()}
