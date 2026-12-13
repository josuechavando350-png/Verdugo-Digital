// Audit the actual portable file. Supply it once over DevTools pipes with no server.
import fs from 'node:fs'
import path from 'node:path'
import {createHash} from 'node:crypto'
import puppeteer from 'puppeteer-core'
import lighthouse from 'lighthouse'

const folder=path.resolve(process.argv[2])
const body=fs.readFileSync(path.join(folder,process.argv[3]==='product'?'Verdugo-3D.html':'studio.html'))
const url='https://local.invalid/'
const browser=await puppeteer.launch({pipe:true,executablePath:process.env.CHROME_PATH,
  args:['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking','--disable-default-apps','--disable-sync']})
try{
  const page=await browser.newPage()
  await page.setRequestInterception(true)
  const blocked=[]
  let served=0
  page.on('request',req=>{
    if(req.url()===url&&req.isNavigationRequest()&&req.frame()===page.mainFrame()){
      served++
      return req.respond({status:200,contentType:'text/html; charset=utf-8',body})
    }
    if(req.url()===url||req.url()===url+'favicon.ico')return req.respond({status:204})
    if(/^(data|blob):/.test(req.url()))return req.continue()
    blocked.push(req.resourceType())
    return req.abort()
  })
  const {lhr}=await lighthouse(url,{onlyCategories:['performance','accessibility'],logLevel:'error',
    disableStorageReset:true,formFactor:'mobile',throttlingMethod:'provided'},undefined,page)
  if(lhr.runtimeError||!served||blocked.length||!await page.$('[data-unit]'))throw Error(lhr.runtimeError?.message||'Visor no cargado')
  const score=k=>Math.round(100*lhr.categories[k].score)
  const metric=k=>Math.round(lhr.audits[k].numericValue)
  const summary={browserPipe:true,served,blocked,bytes:body.length,sha256:createHash('sha256').update(body).digest('hex'),
    version:lhr.lighthouseVersion,performance:score('performance'),accessibility:score('accessibility'),
    lcpMs:metric('largest-contentful-paint'),fcpMs:metric('first-contentful-paint'),
    failed:Object.entries(lhr.audits).filter(([,audit])=>audit.score===0).map(([name])=>name)}
  if(!summary.lcpMs||!summary.fcpMs||!summary.performance)throw Error('Sin mediciones de carga')
  console.log(summary)
  fs.writeFileSync(path.join(folder,'performance.json'),JSON.stringify(summary,null,2))
}finally{await browser.close()}
