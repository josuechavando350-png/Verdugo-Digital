import pixelmatch from 'pixelmatch'
import {PNG} from 'pngjs'
import {chromium} from 'playwright'
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const out=path.resolve(process.argv[2])
const plus=!!process.argv[3],base=plus?path.resolve(process.argv[3]):out
const more=plus?['recorte.png','jardin.glb','espacios.ids']:[]
const read=name=>fs.readFileSync(path.join(more.includes(name)||name==='mobile.png'?out:base,name))
const units=JSON.parse(read('units.json'))
const hash=b=>createHash('sha256').update(b).digest('hex')
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
  args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try {
  const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
  page.setDefaultTimeout(26000)
  const errors=[],network=[]
  const {field,stops}=JSON.parse(read('walk.json'))
  if(plus&&field)more.push('nube.las','terreno.obj')
  const data=name=>JSON.parse(fs.readFileSync(path.join(out,name+'.json')))
  const sun=plus?data('sun'):null, track=plus?data('track'):null
  page.on('console',m=>{if(m.type()==='warning'&&m.text().includes('Error'))console.log(m.text().slice(0,140))})
  page.on('pageerror',error=>{console.log(error.message.slice(0,180));errors.push(error.message.slice(0,120))})
  page.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,200))})
  page.on('request',r=>{if(/^https?:/i.test(r.url()))network.push(r.resourceType())})
  const tap=sel=>page.locator(sel).first().tap()
  const screen=name=>page.screenshot({path:path.join(out,name+'.png')})
  await page.goto(pathToFileURL(path.join(out,'studio.html')).href)
  await page.locator('.pin').first().waitFor()
  await page.evaluate(()=>document.querySelector('figure img').decode())
  await screen('mobile')
  await page.reload()
  await page.locator('.pin').first().waitFor()
  await page.evaluate(()=>document.querySelector('figure img').decode())
  const a=PNG.sync.read(read('mobile.png')),b=PNG.sync.read(await page.screenshot())
  const difference=pixelmatch(a.data,b.data,null,a.width,a.height)
  assert(difference<330)
  for(const u of units){
    await tap('[data-unit="'+u.n+'"]')
    assert((await page.textContent('.unit h2')).includes(String(u.n).padStart(2,'0')))
  }
  for(const mode of ['IA','Planta','3D','Detalle','Mapa']){
    console.log(mode)
    await tap('[data-mode="'+mode+'"]')
    if(plus&&mode==='IA'){
      await tap('[data-matte="2"]')
      await page.evaluate(()=>document.querySelector('.preview-2 img').decode())
      assert.equal(await page.evaluate(()=>document.querySelector('.preview-2 img').naturalWidth),data('matte').width)
      await screen('cutout')
      await tap('[data-matte="0"]')
    }
    if(mode==='3D'){
      await page.waitForSelector('#tuning[data-digits=ready][data-tier]')
      await tap('#tuning .lil-title')
      await page.waitForSelector('#tuning .lil-controller')
      await page.waitForTimeout(350)
      await screen("tuning")
      await page.locator("#tuning input").first().fill("0.1")
      await page.locator("#tuning input").first().press("Enter")
      await page.waitForSelector('#tuning[data-digits=ready][data-tier]')
      await tap('#tuning .lil-title')
      await page.waitForFunction(()=>document.querySelector('figure canvas').width>300)
    }
    if(mode==='Detalle'){
      await page.waitForFunction(()=>document.querySelector('.mask')?.naturalWidth>0)
      await screen('detail')
      await tap('#overlay')
      await page.waitForSelector('.mask',{state:'detached'})
    }
    if(mode==='Mapa'){
      await page.waitForSelector('.plot[data-ready="yes"]')
      await page.waitForTimeout(600)
      await screen('map')
    }
    assert(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth))
  }
  await tap('[data-mode="Vista"]')
  await tap('#lab summary')
  await tap('#sound')
  assert.equal(await page.getAttribute('#sound','aria-pressed'),'true')
  if(units.length>1){
    const next=await page.locator('[data-like]').first().getAttribute('data-like')
    await tap('[data-like]')
    assert.equal(await page.getAttribute('[data-unit="'+next+'"]','aria-pressed'),'true')
  }
  const files=[]
  for(const link of await page.locator('.downloads a').all()){
    const [dl]=await Promise.all([page.waitForEvent('download'),link.tap()])
    const file=dl.suggestedFilename()
    assert.equal(hash(read(({'terreno.glb':'survey/terreno.glb','color.sog':'fit/color.sog'})[file]??file)),hash(fs.readFileSync(await dl.path())))
    files.push(file)
  }
  assert.deepEqual(files.sort(),[...more,'mobile.glb','editable.glb','ground.glb','relief.glb','zones.ifc','materials.mtlx','huellas.dwg',...(field?['terreno.glb','color.sog']:[])].sort())
  await tap('#panel')
  await page.locator('#state').selectOption('apartado')
  await page.fill('#price','3350000')
  await tap('#commit')
  const id=await page.locator('[data-unit][aria-pressed=true]').getAttribute('data-unit')
  await tap('#backup summary')
  const [copy]=await Promise.all([page.waitForEvent('download'),tap('#source-save')])
  const project=JSON.parse(fs.readFileSync(await copy.path()))
  const row=project.condos.find(u=>String(u.n)===id)
  assert.equal(row.precio,3350000)
  assert.equal(row.estatus,'apartado')
  const [edition]=await Promise.all([page.waitForEvent('download'),tap('#edition')])
  const fresh=await browser.newPage({viewport:{width:360,height:780},offline:true})
  fresh.setDefaultTimeout(22000)
  fresh.on('pageerror',e=>errors.push(e.message.slice(0,120)))
  fresh.on('request',r=>{if(/^https?:/i.test(r.url()))network.push(r.resourceType())})
  const file=path.join(path.dirname(await edition.path()),'portable.html')
  await edition.saveAs(file)
  await fresh.goto(pathToFileURL(file).href)
  await fresh.locator('[data-unit="'+id+'"]').click()
  assert.equal((await fresh.textContent('.price')).replace(/\D/g,''),'3350000')
  assert.equal((await fresh.textContent('#status')).toLowerCase(),'apartado')
  assert.equal(await fresh.evaluate(()=>localStorage.length),0)
  await fresh.close()
  await page.reload()
  await tap('[data-unit="'+id+'"]')
  assert.equal((await page.textContent('.price')).replace(/\D/g,''),'3350000')
  assert.equal((await page.textContent('#status')).toLowerCase(),'apartado')
  const live=async mode=>{
    console.log(mode)
    await tap('[data-mode="'+mode+'"]')
    await page.waitForSelector('.journey canvas[data-focus="'+id+'"]')
    assert.equal(await page.getAttribute('#live-unit','data-id'),id)
    assert.match(await page.textContent('#live-unit'),/apartado.*3,350,000/)
    assert(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth))
  }
  let samples=0
  if(field){
    await live('Terreno')
    await page.waitForSelector('.journey canvas[data-samples]')
    await page.waitForTimeout(450)
    await screen('field')
    await tap('#house')
    assert.equal(await page.getAttribute('#house','aria-pressed'),'false')
    await tap('#cloud')
    await page.waitForSelector('#cloud[aria-pressed=true]')
    samples=Number(await page.getAttribute('.journey canvas','data-splats'))
    assert.equal(samples,field.samples)
    await page.waitForTimeout(850)
    await screen('cloud')
    await tap('#cloud')
    await page.waitForSelector('#cloud[aria-pressed=false]')
  }
  await live('Recorrido')
  await tap('[data-unit="'+stops[0].n+'"]')
  await page.waitForSelector('.journey canvas[data-position="0.000"]')
  await page.waitForTimeout(350)
  if(plus){
    await page.waitForSelector('canvas[data-garden="'+data('garden').instances+'"]')
    await page.waitForSelector('canvas[data-sun="2-39"]')
    await page.evaluate(()=>window.scrollTo(0,0))
    await page.waitForTimeout(330)
    const canvas=()=>page.locator('.journey canvas').screenshot()
    const baseline=await canvas()
    await screen('sunset')
    await tap('#plants')
    assert.equal(await page.getAttribute('#plants','aria-pressed'),'false')
    await page.waitForTimeout(300)
    assert.notEqual(hash(baseline),hash(await canvas()))
    await tap('#plants')
    await tap('[data-season="1"]')
    await page.locator('#hour').fill('22')
    await page.waitForSelector('canvas[data-sun="1-22"]')
    await page.waitForTimeout(400)
    await screen('noon')
    assert.notEqual(hash(baseline),hash(await canvas()))
    await tap('#fins summary')
    await page.locator('#slats').fill('120')
    await page.waitForSelector('canvas[data-blades="120"]')
    const angles=data('motion').banks.filter(b=>b.n===stops[0].n).map(b=>b.stop_deg.toFixed(1)+'°')
    assert.deepEqual(await page.locator('#fins strong').allTextContents(),angles)
    await screen('rotation')
    await page.locator('#slats').fill('0')
    await tap('#fins summary')
    await tap('[data-season="0"]')
    assert(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth))
  }
  await screen('walk')
  if(stops.length>1){
    await tap('#next')
    await page.waitForSelector('.journey canvas[data-position="1.000"]')
    assert.equal(await page.getAttribute('[data-unit][aria-pressed=true]','data-unit'),String(stops[1].n))
    await tap('#previous')
    await page.waitForSelector('.journey canvas[data-position="0.000"]')
  }
  for(const [i,stop] of stops.entries()){
    await tap('[data-unit="'+stop.n+'"]')
    await page.waitForSelector('.journey canvas[data-position="'+i+'.000"][data-focus="'+stop.n+'"]')
    assert.equal(await page.getAttribute('#live-unit','data-id'),String(stop.n))
    if(plus){
      assert.equal(Number(await page.getAttribute('canvas[data-frame]','data-frame')),i*track.steps)
      assert.deepEqual(await page.locator('#solar > .hours strong').allTextContents(),sun.units[stop.n].map(h=>h[0].toFixed(1)+' h'))
    }
  }
  await tap('[data-mode="Planta"]')
  assert.equal(await page.getAttribute('[data-map="'+id+'"]','class'),'apartado')
  assert.deepEqual(errors,[])
  assert.deepEqual(network,[])
  fs.writeFileSync(path.join(out,'mobile.json'),JSON.stringify({...(plus?{sun:true,garden:true,cutout:true,track:true,slats:true}:{}),offline:true,difference,errors,network,files,units:units.length,
    priceReload:true,statusReload:true,samples,stops:stops.length,shared:true,sourceSaved:true,portableReload:true,mask:true,plan:true,interactiveMap:true,three:true,soundControl:true}))
} finally {await browser.close()}
