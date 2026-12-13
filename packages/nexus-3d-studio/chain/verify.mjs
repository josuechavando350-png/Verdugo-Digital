import pixelmatch from 'pixelmatch'
import {PNG} from 'pngjs'
import {chromium} from 'playwright'
import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const out=path.resolve(process.argv[2])
const units=JSON.parse(fs.readFileSync(path.join(out,'units.json')))
const read=name=>fs.readFileSync(path.join(out,name))
const hash=b=>createHash('sha256').update(b).digest('hex')
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
  args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try {
  const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
  page.setDefaultTimeout(11000)
  const errors=[],network=[]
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
    assert.equal(hash(read(file)),hash(fs.readFileSync(await dl.path())))
    files.push(file)
  }
  assert.equal(files.length,6)
  await tap('#panel')
  await page.locator('#state').selectOption('apartado')
  await page.fill('#price','3350000')
  await tap('#commit')
  const id=await page.locator('[data-unit][aria-pressed=true]').getAttribute('data-unit')
  await page.reload()
  await tap('[data-unit="'+id+'"]')
  assert.equal((await page.textContent('.price')).replace(/\D/g,''),'3350000')
  assert.equal((await page.textContent('#status')).toLowerCase(),'apartado')
  assert.deepEqual(errors,[])
  assert.deepEqual(network,[])
  fs.writeFileSync(path.join(out,'mobile.json'),JSON.stringify({offline:true,difference,errors,network,files,units:units.length,
    priceReload:true,statusReload:true,mask:true,plan:true,interactiveMap:true,three:true,soundControl:true}))
} finally {await browser.close()}
