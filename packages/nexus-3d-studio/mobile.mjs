import {chromium} from 'playwright'
import fs from 'node:fs/promises'
import path from 'node:path'
import {createServer} from 'node:http'
import {createServer as reserve} from 'node:net'
import assert from 'node:assert/strict'
import lighthouse from 'lighthouse'

const [site, folder] = process.argv.slice(2)
const types={'.html':'text/html','.js':'application/javascript','.wasm':'application/wasm','.mp4':'video/mp4','.jpg':'image/jpeg',
 '.png':'image/png','.glb':'model/gltf-binary','.txt':'text/plain'}
const server=createServer(async (req,res)=>{
  const filename=req.url==='/'?'index.html':req.url.slice(1)
  if(!/^(assets\/)?[\w-]+\.(html|js|wasm|mp4|jpg|png|glb|txt)$/.test(filename)){
    res.writeHead(404);res.end();return
  }
  try{
    const body=await fs.readFile(path.join(site,filename))
    res.writeHead(200,{'content-type':types[path.extname(filename)],'content-length':body.length})
    res.end(body)
  }catch {res.writeHead(404);res.end()}
})
await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
const url='http://127.0.0.1:'+server.address().port+'/'
const tmp=reserve()
await new Promise(ok=>tmp.listen(0,'127.0.0.1',ok))
const port=tmp.address().port
await new Promise(ok=>tmp.close(ok))
const dest=name=>path.join(folder,name)
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true,
 args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist',
       '--remote-debugging-address=127.0.0.1','--remote-debugging-port='+port]})
try{
 const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},deviceScaleFactor:1})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',msg=>{if(msg.type()==='error')console.log(msg.text())})
 await page.goto(url)
 assert.ok(await page.locator('#hero').evaluate(im=>im.naturalWidth>0))
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390)
 await page.screenshot({path:dest('mobile.png'),fullPage:true})
 await page.locator('[data-tab="model"]').tap()
 await page.waitForSelector('#model[data-ready=true]',{timeout:25000})
 assert.equal(await page.locator('#model').getAttribute('data-textures'),'3')
 assert.equal(await page.locator('#model').getAttribute('data-camera'),'2')
 await page.locator('#tour').fill('62')
 await page.screenshot({path:dest('model.png'),fullPage:true})
 await page.locator('#reset').tap()
 await page.locator('[data-tab="plan"]').tap()
 await page.waitForFunction(()=>document.getElementById('plan').naturalWidth>0)
 await page.locator('[data-tab="hero"]').tap()
 assert.ok(await page.locator('#hero').isVisible())
 assert.deepEqual(errors,[])
 await page.close()
 const {lhr}=await lighthouse(url,{port,hostname:'127.0.0.1',onlyCategories:['performance'],
                                  logLevel:'error',formFactor:'mobile',output:'json'})
 if(lhr.runtimeError || lhr.categories.performance.score===null) throw Error(JSON.stringify(lhr.runtimeError))
 const report={browser:browser.version(),device:'Chromium, 390 x 844, touch emulated',
   views:['hero','model','plan'],lighthouse:lhr.lighthouseVersion,profile:lhr.configSettings.formFactor,
   performance:Math.round(100*lhr.categories.performance.score),
   lcp_ms:lhr.audits['largest-contentful-paint'].numericValue,
   cls:lhr.audits['cumulative-layout-shift'].numericValue,
   notes:lhr.runWarnings}
 await fs.writeFile(dest('mobile.json'),JSON.stringify(report,null,2)+'\n')
 console.log(report)
 if(report.performance<90) process.exitCode=1
} finally{
 await browser.close()
 server.close()
}
