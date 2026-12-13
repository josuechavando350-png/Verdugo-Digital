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
  await page.waitForSelector('.pin')
  await page.evaluate(()=>document.querySelector('figure img').decode())
  assert.equal(page.frames().length,1)
  const sample=await page.evaluate(()=>window.VD.rows[Math.min(2,window.VD.rows.length-1)].n)
  const tap=selector=>page.locator(selector).first().tap()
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
  await record(38)
  await touch('[data-unit="'+sample+'"]')
  await record(23)
  await touch('[data-mode="Planta"]')
  await record(30)
  await touch('#edit')
  await record(32)
  await page.mouse.move(177,194)
  await page.mouse.down()
  for(let k=1;k<=20;k++){
    await page.mouse.move(177+6*k,194+3*k)
    await record(2)
  }
  await page.mouse.up()
  await touch('#bowl')
  await record(24)
  await touch('#sample')
  await record(18)
  await page.evaluate(()=>window.scrollTo(0,document.body.scrollHeight))
  await record(16)
  await touch('[aria-label="Olivo"]')
  for(let k=0;k<=12;k++){
    await page.locator('#diameter').fill(String(36.3+k))
    await record(2)
  }
  await record(12)
  await touch('#place')
  const frame=page
  await frame.locator('.journey canvas[data-garden]').waitFor()
  assert(Number(await page.getAttribute('#root','data-placed'))>0)
  await page.waitForTimeout(500)
  await record(42)
  await frame.locator('[data-mode="Vista"]').tap()
  await frame.locator('.pin').first().waitFor()
  await record(32)
  await touch('#docs')
  await record(32)
  const [file]=await Promise.all([page.waitForEvent('download'),touch('#archive')])
  assert.equal(file.suggestedFilename(),'Proyecto-3D.zip')
  await page.waitForTimeout(160)
  await record(39)
  await tap('#model')
  await record(30)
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
