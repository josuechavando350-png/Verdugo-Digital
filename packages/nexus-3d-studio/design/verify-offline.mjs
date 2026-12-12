import {createServer} from 'node:http'
import {chromium} from 'playwright'
import fs from 'node:fs/promises'
import assert from 'node:assert/strict'
import path from 'node:path'
const [dir,output]=process.argv.slice(2)
const types={'.html':'text/html','.js':'application/javascript','.png':'image/png','.webmanifest':'application/manifest+json'}
const server=createServer(async(req,res)=>{
 try{
  const name=req.url.split('?')[0].slice(1)
  if(!['index.html','sw.js','app.webmanifest','icon-192.png','icon-512.png'].includes(name))throw Error()
  const body=await fs.readFile(path.join(dir,name))
  res.writeHead(200,{'content-type':types[path.extname(name)]});res.end(body)
 }catch{res.writeHead(404);res.end()}
})
await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
try{
 const ctx=await browser.newContext({isMobile:true,hasTouch:true,viewport:{width:390,height:844}})
 const page=await ctx.newPage()
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:'+server.address().port+'/index.html')
 await page.waitForFunction(async()=>!!(await navigator.serviceWorker.getRegistration())?.active,{},{timeout:30000})
 await ctx.setOffline(true)
 const response=await page.reload()
 assert.ok(response.fromServiceWorker())
 const keys=await page.evaluate(async()=>await caches.keys())
 assert.ok(keys.some(k=>k.startsWith('workbox-precache')))
 await page.locator('[data-mode=Planta]').tap()
 await page.locator('.plan').waitFor()
 assert.deepEqual(errors,[])
 await fs.writeFile(output,JSON.stringify({offlineReload:true,serviceWorker:true,plan:true,errors},null,2))
}finally{await browser.close();server.close()}
