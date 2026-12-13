// A private screen recording of actual mobile interactions. No mock UI or network.
import {chromium} from 'playwright'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'

const [html,folder]=process.argv.slice(2).map(p=>path.resolve(p))
const video=path.join(folder,'demostracion.mp4')
const sha=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const input=sha(html)
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,
  args:['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader']})
const requests=[],errors=[]
let encoder
try{
  const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},deviceScaleFactor:2,offline:true})
  page.setDefaultTimeout(24000)
  page.on('request',r=>{if(/^https?:/i.test(r.url()))requests.push(r.resourceType())})
  page.on('pageerror',e=>errors.push(e.message.slice(0,80)))
  await page.goto(pathToFileURL(html).href)
  await page.locator('.pin').first().waitFor()
  const {units,demo}=await page.evaluate(()=>({units:window.INITIAL.project.condos.map(r=>r.n),
    demo:window.INITIAL.extension.walk.field?.synthetic===true}))
  assert(demo&&units.length>=2,'La demostración requiere un estudio simulado con dos unidades')
  const plus=await page.evaluate(()=>!!window.INITIAL.extension.plus)
  const n=units[1]
  const tap=async selector=>page.locator(selector).first().tap()
  const mode=async name=>tap('[data-mode="'+name+'"]')
  encoder=spawn('ffmpeg',['-nostdin','-v','error','-n','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','pipe:0',
    '-an','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',video],
    {stdio:['pipe','ignore','inherit']})
  const finished=once(encoder,'close')
  let frames=0
  async function record(count=1){
    const image=await page.screenshot({type:'jpeg',quality:94})
    for(let i=0;i<count;i++){
      if(!encoder.stdin.write(image))await once(encoder.stdin,'drain')
      frames++
    }
  }
  async function touch(selector){
    const target=page.locator(selector).first()
    await target.scrollIntoViewIfNeeded()
    await target.evaluate(el=>el.style.boxShadow='0 0 0 4px #e99142,0 0 0 9px #e9914255')
    await record(7)
    await target.evaluate(el=>el.style.removeProperty('box-shadow'))
    await target.tap()
  }
  const top=()=>page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}))
  const unit='[data-unit="'+n+'"]'
  await record(36)
  await touch(unit)
  await record(20)
  await touch('#panel')
  await page.locator('#editor').scrollIntoViewIfNeeded()
  await record(22)
  await page.selectOption('#state','apartado')
  await page.fill('#price','3350000')
  await record(20)
  await touch('#commit')
  await page.locator('[role="status"]').waitFor()
  await record(26)
  await top()
  await tap('#panel')
  await top()
  await record(26)
  await touch('[data-mode="Planta"]')
  assert.equal(await page.getAttribute('[data-map="'+n+'"]','class'),'apartado')
  await record(30)
  await touch('[data-mode="Recorrido"]')
  await page.locator('.journey canvas[data-focus="'+n+'"]').waitFor()
  await page.waitForTimeout(400)
  await record(30)
  const width=await page.locator('.strip').evaluate(el=>el.scrollWidth-el.clientWidth)
  const start=await page.locator('.strip').evaluate(el=>el.scrollLeft)
  const target=start<width*.5?width:0
  for(let k=1;k<=84;k++){
    const f=k/84
    const x=start+(target-start)*f*f*(3-2*f)
    await page.locator('.strip').evaluate(async(el,x)=>{
      el.scrollLeft=x
      await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))
    },x)
    await record()
  }
  const moved=await page.locator('.strip').evaluate(el=>el.scrollLeft)
  assert(Math.abs(moved-start)>width*.4)
  await record(14)
  if(plus){
    await top()
    await touch('[data-season="0"]')
    await record(25)
    for(let i=8;i<=43;i++){
      await page.locator('#hour').fill(String(i))
      await page.waitForSelector('canvas[data-sun="0-'+i+'"]')
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))))
      await record(2)
    }
    await touch('[data-season="1"]')
    await record(28)
    await touch('#fins summary')
    await page.evaluate(()=>document.querySelector('.journey').scrollIntoView({block:'start'}))
    for(let i=0;i<=120;i+=6){
      await page.locator('#slats').fill(String(i))
      await page.waitForSelector('canvas[data-blades="'+i+'"]')
      await record(2)
    }
    await record(32)
    await top()
    await touch('[data-mode="IA"]')
    await touch('[data-matte="2"]')
    await page.evaluate(()=>document.querySelector('.preview-2 img').decode())
    await record(38)
  }
  await touch('[data-mode="Terreno"]')
  await page.locator('.journey canvas[data-samples]').waitFor()
  await page.waitForTimeout(350)
  await record(24)
  await touch('#house')
  await touch('#cloud')
  await page.locator('#cloud[aria-pressed=true]').waitFor()
  await page.waitForTimeout(900)
  await record(32)
  await mode('Vista')
  await tap(unit)
  await record(42)
  assert.deepEqual(errors,[])
  assert.deepEqual(requests,[])
  encoder.stdin.end()
  assert.equal((await finished)[0],0)
  const info=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-of','json',video])) .streams[0]
  assert.equal(+info.nb_frames,frames)
  assert.equal(sha(html),input)
  const proof={input,video:sha(video),frames,duration:+info.duration,width:info.width,height:info.height,requests,errors}
  fs.writeFileSync(path.join(folder,'showcase.json'),JSON.stringify(proof,null,2))
  console.log(proof)
}finally{if(encoder&&encoder.exitCode===null)encoder.kill();await browser.close()}
