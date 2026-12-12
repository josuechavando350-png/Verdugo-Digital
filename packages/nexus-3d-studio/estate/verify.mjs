import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs/promises'
import assert from 'node:assert/strict'
import pixelmatch from 'pixelmatch'
import {PNG} from 'pngjs'
import validator from 'gltf-validator'
const [file,folder,target,baseline]=process.argv.slice(2)
await fs.mkdir(target,{recursive:true})
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
 args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try{
 const errors=[],requests=[]
 const p=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
 p.setDefaultTimeout(25000)
 p.on('pageerror',e=>{console.error(e.message);errors.push(e.message)})
 p.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())})
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,200))})
 const find=s=>p.locator(s),tap=s=>find(s).tap()
 await p.goto(pathToFileURL(file).href)
 await find('#panel').waitFor()
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390)
 const snap=async key=>await p.screenshot({path:target+'/'+key+'.png',animations:'disabled'})
 await snap('inicio')
 const original=await find('.legend').textContent()
 const expected=await p.evaluate(()=>window.INITIAL.project.condos)
 for(const {n,estatus} of expected){
   await tap('[data-unit="'+n+'"]')
   assert.equal(await find('#status').textContent(),estatus)
   assert.equal(await find('h2').textContent(),'Condo '+String(n).padStart(2,'0'))
   const href=await find('#contact').getAttribute('href')
   assert.ok(href.startsWith('https://wa.me/')&&decodeURIComponent(href).includes(await find('h2').textContent()))
 }
 await tap('.pin[aria-label^="Ver condo 3,"]')
 assert.equal(await find('#status').textContent(),'apartado')
 await tap('[data-mode=Planta]')
 await tap('[data-map="5"]')
 assert.equal(await find('#status').textContent(),'vendido')
 await snap('planta')
 await tap('[data-mode="3D"]')
 await find('canvas').waitFor()
 assert.ok(await find('canvas').evaluate(c=>!!c.getContext('webgl2')))
 await snap('modelo')
 await tap('[data-mode=IA]')
 await find('img.depth').evaluate(i=>i.decode())
 await snap('ia')
 await tap('[data-mode=Vista]')
 await tap('[data-unit="1"]')
 await tap('#panel')
 await find('#state').selectOption('vendido')
 await find('#price').fill('-1');await tap('#commit')
 assert.equal(await find('#status').textContent(),'disponible')
 await find('#price').fill('3200000');await tap('#commit')
 assert.match(await find('.price').textContent(),/3,200,000/)
 assert.equal(await find('#status').textContent(),'vendido')
 assert.notEqual(original,await find('.legend').textContent())
 await snap('panel')
 await tap('#backup summary')
 const [download]=await Promise.all([p.waitForEvent('download'),tap('#export')])
 await download.saveAs(target+'/copia.json')
 await p.reload()
 await find('#panel').waitFor()
 assert.equal(await find('#status').textContent(),'vendido')
 await tap('#panel')
 await find('#price').fill('');await find('#state').selectOption('disponible');await tap('#commit')
 assert.equal(await find('.legend').textContent(),original)
 await tap('#backup summary')
 await find('#upload').setInputFiles({name:'bad.json',mimeType:'application/json',buffer:Buffer.from('{"id":"bad","items":[]}')})
 await p.getByText('Respaldo no válido',{exact:false}).waitFor()
 await find('#upload').setInputFiles(target+'/copia.json')
 await find('#restore').waitFor()
 assert.equal(await find('#status').textContent(),'disponible')
 await tap('#restore')
 assert.equal(await find('#status').textContent(),'vendido')
 await p.evaluate(()=>localStorage.clear())
 await p.reload();await find('#panel').waitFor()
 await p.evaluate(()=>window.scrollTo(0,0))
 await find('figure:first-child img').evaluate(im=>im.decode())
 const reload=await snap('recarga')
 const reference=PNG.sync.read(await fs.readFile((baseline||target)+'/inicio.png'))
 const actual=PNG.sync.read(reload)
 assert.deepEqual([actual.width,actual.height],[reference.width,reference.height])
 const diff=new PNG({width:actual.width,height:actual.height})
 const changed=pixelmatch(reference.data,actual.data,diff.data,actual.width,actual.height,{threshold:.1})
 await fs.writeFile(target+'/diff.png',PNG.sync.write(diff))
 assert.ok(changed/(actual.width*actual.height)<.001,'Cambio visual por encima del 0.1%')
 const desk=await browser.newPage({viewport:{width:1440,height:910},offline:true})
 await desk.goto(pathToFileURL(file).href)
 await desk.locator('#panel').waitFor()
 await desk.screenshot({path:target+'/desktop.png'})
 for(const u of expected){
   await desk.locator('[data-unit="'+u.n+'"]').click()
   await desk.pdf({path:target+'/Ficha-'+String(u.n).padStart(2,'0')+'.pdf',format:'A4',printBackground:true,preferCSSPageSize:true})
 }
 const validation={}
 for(const name of ['master.glb','depth/relieve.glb']){
   const r=await validator.validateBytes(await fs.readFile(folder+'/'+name))
   assert.equal(r.issues.numErrors,0)
   validation[name]={errors:r.issues.numErrors,warnings:r.issues.numWarnings}
 }
 assert.deepEqual(errors,[]);assert.deepEqual(requests,[])
 const result={offline:true,mobile:'390x844',desktop:'1440x910',units:expected.length,priceEdit:true,statusEdit:true,
   invalidRejected:true,backupRestored:true,reloadRetained:true,errors,requests,changedPixels:changed,
   comparison:baseline?'approved reference':'reload',validation}
 await fs.writeFile(target+'/panel.json',JSON.stringify(result,null,2));console.log(result)
}finally{await browser.close()}
