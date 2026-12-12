import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import fs from 'node:fs/promises'
import assert from 'node:assert/strict'
const [file,out]=process.argv.slice(2)
const chromiumArgs=['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist']
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,args:chromiumArgs})
try{
 await fs.mkdir(out,{recursive:true})
 const page=await browser.newPage({isMobile:true,hasTouch:true,offline:true,viewport:{width:390,height:844}})
 const errors=[]
 page.on('pageerror',e=>{errors.push(e.message);console.log(e.message.slice(0,200))})
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.type(),m.text().slice(0,220))})
 await page.goto(pathToFileURL(file).href)
 await page.waitForSelector('canvas[data-ready=true]',{timeout:20000})
 const canvas=page.locator('canvas').first()
 const save=name=>page.screenshot({path:path.join(out,name+'.png'),fullPage:true})
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390)
 await save('relieve')
 await page.locator('#house').tap()
 assert.equal(await page.locator('#house').getAttribute('aria-pressed'),'false')
 await page.locator('#house').tap()
 await page.locator('#measure').tap()
 const rect=await canvas.boundingBox()
 for(const x of [.28,.72])await page.touchscreen.tap(rect.x+rect.width*x,rect.y+rect.height*.51)
 const result=await page.locator('#reading').textContent()
 assert.match(result,/Distancia · \d+\.\d+ m/)
 await save('medicion')
 await page.locator('#measure').tap()
 await page.locator('#sog').tap()
 await page.waitForSelector('canvas[data-splats]',{timeout:20000})
 const splats=Number(await canvas.getAttribute('data-splats'))
 const expected=await page.evaluate(()=>JSON.parse(document.getElementById('assets').textContent).quality.mesh.splats)
 assert.equal(splats,expected)
 await page.waitForTimeout(1400)
 await save('gaussianas')
 await page.locator('#mesh').tap()
 assert.equal(await page.locator('#mesh').getAttribute('aria-pressed'),'true')
 await page.locator('#start').tap()
 assert.deepEqual(errors,[])
 const data={colorFit:await canvas.getAttribute('data-fit')==='true',browser:browser.version(),viewport:[390,844],offline:true,measurement:result,splats,errors}
 await fs.writeFile(path.join(out,'mobile.json'),JSON.stringify(data,null,2)+'\n')
 console.log(data)
} finally{await browser.close()}
