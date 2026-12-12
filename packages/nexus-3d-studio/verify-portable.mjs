import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
  args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try {
 const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},offline:true})
 const errors=[]
 page.on('pageerror',error=>{console.log(error.message);errors.push(error.message)})
 page.on('console',m=>{if(m.type()==='error') console.log(m.text())})
 await page.goto(pathToFileURL(process.argv[2]).href)
 await page.locator('[data-tab="model"]').tap({timeout:5000})
 await page.waitForSelector('#model[data-ready=true]',{timeout:12000})
 assert.equal(await page.locator('#model').getAttribute('data-textures'),'3')
 await page.locator('#tour').fill('85')
 await page.locator('[data-tab="plan"]').tap()
 await page.waitForFunction(()=>document.getElementById('plan').naturalWidth>0,null,{timeout:5000})
 assert.ok(await page.locator('#download').evaluate(a=>a.href.startsWith('data:model/gltf-binary')))
 if(await page.locator('#clip').isVisible()){
   await page.locator('#seek').fill('50')
   await page.waitForFunction(()=>{const v=document.querySelector('video')
     return v.videoWidth===960 && v.readyState>=2 && v.currentTime>1},null,{timeout:12000})
   assert.equal(await page.locator('video').evaluate(v=>v.duration),4)
   const scroll=async fraction=>page.evaluate(f=>{
     const section=document.querySelector('#clip')
     window.scrollTo(0,section.getBoundingClientRect().top+window.scrollY-innerHeight*.22+
       f*(section.offsetHeight-innerHeight*.74))
   },fraction)
   await scroll(.1)
   await page.waitForFunction(()=>document.querySelector('video').currentTime<.65,null,{timeout:4500})
   await scroll(.85)
   await page.waitForFunction(()=>document.querySelector('video').currentTime>3,null,{timeout:4500})
   console.log('OK · video local, control manual y desplazamiento hacia ambos extremos')
 }
 assert.deepEqual(errors,[])
 console.log('OK · sin conexión')
} finally {await browser.close()}
