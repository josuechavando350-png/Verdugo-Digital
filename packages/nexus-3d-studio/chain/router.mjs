import {Hono} from 'hono'
// Data binding is supplied in memory by the local harness only.
const app=new Hono()
app.get('/units/:id',ctx=>{
  const id=ctx.req.param('id')
  if(!/^[1-9][0-9]{0,2}$/.test(id))return ctx.json({invalid:true},400)
  const row=ctx.env?.UNITS?.find(r=>r.n===Number(id))
  if(!row)return ctx.json({missing:true},404)
  return ctx.json(row,200,{'Cache-Control':'no-store'})
})
export default app
