import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {pathToFileURL} from 'node:url'
import os from 'node:os'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'
const out=path.resolve(process.argv[2])
const read=name=>JSON.parse(fs.readFileSync(path.join(out,name)))
const save=(name,data)=>fs.writeFileSync(path.join(out,name),JSON.stringify(data,null,2))
const rows=read('catalog.json')
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'n3d-'))
try{
  const worker=path.join(tmp,'worker')
  execFileSync(path.resolve('node_modules/.bin/wrangler'),['deploy',path.resolve('chain/router.mjs'),'--dry-run',
    '--outdir',worker,'--name','private-study','--compatibility-date','2025-12-01'],{
    cwd:tmp,timeout:60000,env:{PATH:process.env.PATH,HOME:tmp,CI:'true',WRANGLER_SEND_METRICS:'false',WRANGLER_CHECK_FOR_UPDATES:'false'}})
  const file=fs.readdirSync(worker).find(f=>/router\.[mc]?js$/.test(f))
  assert(file)
  fs.writeFileSync(path.join(worker,'package.json'),'{"type":"module"}')
  const {default:router}=await import(pathToFileURL(path.join(worker,file)))
  const request=id=>router.request('/units/'+id,{}, {UNITS:rows})
  const delivered=[]
  for(const row of rows){
    const res=await request(row.n)
    assert.equal(res.status,200)
    const data=await res.json()
    assert.deepEqual(data,row)
    delivered.push(data)
  }
  assert.equal((await request('1e1')).status,400)
  assert.equal((await request('999')).status,404)
  save('units.json',delivered)
}finally{fs.rmSync(tmp,{recursive:true,force:true})}
const client=new Client({name:'n3d-local',version:'1.0.0'})
const channel=new StdioClientTransport({command:process.env.N3D_PYTHON||'python',cwd:path.resolve('../..'),
  args:['-m','verdugo','--state',':memory:','mcp']})
try{
  await client.connect(channel)
  const [w,d]=read('layout.json').template_mm_1_100
  const width=Math.min(30,Math.max(16,Math.round(w*.6)))
  const depth=Math.min(16,Math.max(8,Math.round(d*.1)))
  const levels=rows[0].zones.length
  const reply=await client.callTool({name:'verdugo_3d_preview',
    arguments:{request:'Edificio en barra de '+width+' x '+depth+' m con '+levels+' niveles'}})
  assert(!reply.isError)
  const preview=JSON.parse(reply.content[0].text)
  assert.equal(preview.state,'preview')
  assert.equal(preview.building.levels,levels)
  assert.equal(preview.building.width,width)
  assert.equal(preview.building.depth,depth)
  save('alternative.json',preview)
}finally{await client.close()}
