import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
  args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try {
 const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
 const errors=[]
 page.on('pageerror',error=>errors.push(error.message))
 await page.goto(pathToFileURL(process.argv[2]).href)
 await page.locator('[data-tab="model"]').tap({timeout:5000})
 await page.waitForSelector('#model[data-ready=true]',{timeout:12000})
 await page.locator('[data-tab="plan"]').tap()
 await page.waitForFunction(()=>document.getElementById('plan').naturalWidth>0,null,{timeout:5000})
 assert.ok(await page.locator('#download').evaluate(a=>a.href.startsWith('data:model/gltf-binary')))
 assert.deepEqual(errors,[])
 console.log('OK · sin conexión')
} finally {await browser.close()}
