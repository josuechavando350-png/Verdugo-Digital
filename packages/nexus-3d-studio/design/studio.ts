import {assemble,stage,binary} from './geometry'
import {footprints,design} from './layout.mjs'
import {svg,dxf,proposal} from './drawing'

const get=(id:string):any=>document.getElementById(id)
const initial=(window as any).INITIAL
const history=[initial.building]
let cursor=0,b=initial.building,g,model,viewer,noticeTimer,pending
const canvas=document.querySelector('canvas')!
const keys=[['width','Frente',16,30,.1],['depth','Fondo',8,16,.1],['levels','Niveles',1,6,1],
  ['storey','Por piso',2.8,4.2,.05],['terrace','Terraza',1.8,3.6,.05]]
function tell(text){
  get('notice').textContent=text;get('notice').hidden=false
  clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>get('notice').hidden=true,4000)
}
function view(plan){
  get('drawing').hidden=!plan
  get('plan').setAttribute('aria-pressed',String(plan))
  get('volume').setAttribute('aria-pressed',String(!plan))
  document.querySelector<HTMLElement>('.toolbar')!.hidden=plan
  get('legend').textContent=plan?'Corte a 1.20 m · Planta baja':'Arrastra para girar · Usa dos dedos para acercar'
}
try{viewer=stage(canvas)}catch{get('volume').disabled=true;view(true);tell('WebGL no disponible. Puedes editar en planta.')}
get('volume').onclick=()=>view(false)
get('plan').onclick=()=>view(true)
get('center').onclick=()=>viewer.reset()
get('light').onclick=e=>{
  const next=e.currentTarget.getAttribute('aria-pressed')!=='true'
  e.currentTarget.setAttribute('aria-pressed',String(next));viewer.light(next)
}
function refresh(){
  for(const [key] of keys)for(const prefix of ['','slider-'])get(prefix+key).value=b[key]
  for(const button of get('presets').children)
    button.setAttribute('aria-pressed',String(JSON.stringify(footprints[button.dataset.preset])===JSON.stringify(b.outline)))
  get('undo').disabled=cursor===0;get('redo').disabled=cursor===history.length-1
}
function update(next,save=true){
  try{
    const geometry=design(next)
    const instance=assemble(geometry.solids)
    const drawing=svg(next,geometry)
    if(viewer)viewer.show(instance)
    model?.children.forEach(p=>p.geometry.dispose())
    b=next;g=geometry;model=instance
    if(save&&JSON.stringify(history[cursor])!==JSON.stringify(b)){
      history.splice(cursor+1);history.push(b)
      if(history.length>65)history.shift()
      cursor=history.length-1
    }
    get('caption').textContent=b.levels+' niv. · '+g.solids.length+' piezas · Diseño local'
    get('area').textContent=g.area.toFixed(2)+' m²'
    get('height').textContent=g.height.toFixed(2)+' m'
    get('total').textContent=(g.area*b.levels).toFixed(2)+' m²'
    get('drawing').innerHTML=drawing
  }catch(err){tell(err.message)}
  refresh()
}
get('undo').onclick=()=>update(history[--cursor],false)
get('redo').onclick=()=>update(history[++cursor],false)
for(const [name,ring] of Object.entries(footprints)){
  const button=document.createElement('button')
  button.dataset.preset=name
  button.innerHTML='<svg viewBox="0 0 40 24"><polygon points="'+ring.map(([x,y])=>[x*40,24-y*24].join(',')).join(' ')+'"/></svg>'+name
  button.onclick=()=>update({...b,outline:ring})
  get('presets').append(button)
}
for(const [key,name,min,max,step] of keys){
  const row=document.createElement('div')
  row.className='reading'
  row.innerHTML=`<label for="${key}">${name}</label><input aria-label="Regular ${name}" id="slider-${key}" type="range" min="${min}" max="${max}" step="${step}"><input id="${key}" type="number" inputmode="decimal" min="${min}" max="${max}" step="${step}">`
  get('fields').append(row)
  get(key).onchange=e=>update({...b,[key]:e.target.valueAsNumber})
  const slider=get('slider-'+key)
  slider.oninput=()=>update({...b,[key]:slider.valueAsNumber},false)
  slider.onchange=()=>update(b)
}
function save(data,mime,name){
  const a=document.createElement('a')
  const url=URL.createObjectURL(new Blob([data],{type:mime}))
  a.href=url;a.download=name;document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}
async function output(kind){
  const file='Casa-Patio.'+kind
  if(kind==='yaml'){
    const h=g.height
    const distance=Math.max(28,b.width*1.33,h*1.82)
    const camera={position:[-distance*.48,-distance,h*.62],aim:[0,b.depth*.32,h*.49],lens_mm:32}
    save(JSON.stringify({...initial,project:'casa-patio',building:b,camera},null,2),'application/json',file)
  }
  if(kind==='dxf')save(dxf(g),'application/dxf',file)
  if(kind==='svg')save(svg(b,g),'image/svg+xml',file)
  if(kind==='png'){
    if(!viewer)throw Error('La imagen requiere WebGL.')
    viewer.render()
    const value=await new Promise(resolve=>canvas.toBlob(resolve))
    if(!value)throw Error('No se pudo guardar la imagen')
    save(value,'image/png',file)
  }
  if(['glb','stl'].includes(kind))save(await binary(model,kind),kind==='glb'?'model/gltf-binary':'model/stl',file)
}
get('save').onclick=()=>output('yaml')
get('export').onclick=()=>get('download').showModal()
get('close').onclick=()=>get('download').close()
for(const el of get('formats').children)el.onclick=async()=>{
  el.disabled=true
  try{await output(el.dataset.format);get('download').close()}
  catch(e){get('message').textContent='Error al exportar. '+e.message}
  finally{el.disabled=false}
}
get('open').onclick=()=>get('file').click()
get('file').onchange=async event=>{
  const file=event.target.files[0]
  if(!file)return
  event.target.value=''
  try{
    if(file.size>1500000)throw Error('El archivo supera 1.5 MB.')
    const raw=await file.text()
    if(/\.dxf$/i.test(file.name))pending=proposal(raw,b)
    else{
      const data=JSON.parse(raw)
      if(data.units!=='m'||!data.building?.outline||file.size>65536)throw Error('Usa una escena del taller en metros.')
      const {width,depth,levels,storey,terrace,outline}=data.building
      const params={width,depth,levels,storey,terrace,outline}
      pending={b:params,g:design(params)}
    }
    get('candidate').innerHTML=svg(pending.b,pending.g)
    get('summary').textContent='Propuesta de '+pending.b.width.toFixed(3)+' × '+pending.b.depth.toFixed(3)+' m. Se importa solo el diseño del edificio.'
    get('review').showModal()
  }catch(err){pending=null;tell('No se importó. '+err.message)}
}
get('cancel').onclick=()=>{pending=null;get('review').close()}
get('apply').onclick=()=>{if(pending)update(pending.b);pending=null;get('review').close()}
update(b,false)
