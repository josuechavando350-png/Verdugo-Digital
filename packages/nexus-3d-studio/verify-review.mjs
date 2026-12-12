import {chromium} from 'playwright'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import path from 'node:path'
import fs from 'node:fs/promises'
const [file,out]=process.argv.slice(2)
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH})
try {
 const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844},
   acceptDownloads:true,offline:true})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto(pathToFileURL(file).href)
 const submit=page.locator('button')
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390)
 assert.equal(await page.locator('polygon.active').count(),1)
 assert.ok(await submit.isDisabled())
 await page.screenshot({path:path.join(out,'revision.png'),fullPage:true})
 const width=page.locator('input[name=width]'), depth=page.locator('input[name=depth]')
 const check=page.locator('input[type=checkbox]')
 await width.fill('21.6')
 await depth.fill('10.8')
 assert.ok(await submit.isDisabled())
 await check.check()
 assert.ok(await submit.isEnabled())
 await depth.fill('10.7')
 assert.ok(await submit.isDisabled())
 await page.selectOption('select','2')
 assert.equal(await width.inputValue(),'')
 await page.selectOption('select','1')
 await width.fill('21.6')
 await depth.fill('10.8')
 await check.check()
 const download=page.waitForEvent('download')
 await submit.tap()
 const dest=path.join(out,'test-approval.json')
 await (await download).saveAs(dest)
 const result=JSON.parse(await fs.readFile(dest))
 assert.ok(result.confirmed && result.polygon===1 && result.width===21.6 && result.depth===10.8)
 assert.deepEqual(errors,[])
 console.log('OK · revisión sin conexión con datos de prueba')
} finally {await browser.close()}
