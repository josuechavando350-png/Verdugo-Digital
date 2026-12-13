import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js'
import {STLExporter} from 'three/addons/exporters/STLExporter.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {archive} from './archive.mjs'
import {assemble} from '../design/geometry'
import '../estate/app.tsx'

const data=window.VD
const host=document.getElementById('vd').attachShadow({mode:'open'})
host.append(document.getElementById('tools').content.cloneNode(true))
const $=id=>host.getElementById(id)
const root=document.getElementById('root')
const files=data.initial.extension.files
const pristine=files['jardin.glb']
document.getElementById('opening')?.remove()
const project=data.initial.project
const stateKey='vd3d.'+data.initial.depth.inputs.image+(data.initial.edition??'')
const loads=async raw=>(await new GLTFLoader().parseAsync(bytes(raw).buffer,'')).scene
const canvas=$('viewport'),scene=new T.Scene(),camera=new T.PerspectiveCamera(32,1,.001,100)
const controls=new OrbitControls(camera,canvas)
controls.enablePan=false
controls.maxPolarAngle=Math.PI*.83
let renderer,shape,object,shadow
let initialized=false
function startPreview(){
  if(initialized)return
  initialized=true
  try{
    renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
    renderer.setPixelRatio(Math.min(devicePixelRatio,2))
    renderer.toneMapping=T.ACESFilmicToneMapping
    renderer.toneMappingExposure=1.05
  }catch{
    $('guide').textContent='Vista plana · WebGL no disponible'
    $('home').hidden=true
  }
}
function light(x,y,z,power,color){
  const l=new T.DirectionalLight(color,power)
  l.position.set(x,y,z)
  scene.add(l)
}
scene.add(new T.HemisphereLight(0xfff8ee,0xc6b5a2,1.35))
light(3,2,-3,2.5,0xffdcb4)
light(-3,4,2,2.75,0xfff5eb)
light(2,1,3,.5,0xe1efff)
const stamp=document.createElement('canvas')
stamp.width=stamp.height=256
const pen=stamp.getContext('2d'),grad=pen.createRadialGradient(128,128,0,128,128,127)
grad.addColorStop(0,'#35231394');grad.addColorStop(.45,'#48352344');grad.addColorStop(1,'#523c2100')
pen.fillStyle=grad;pen.fillRect(0,0,256,256)
shadow=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:new T.CanvasTexture(stamp),transparent:true,depthWrite:false,side:T.DoubleSide}))
shadow.rotation.x=-Math.PI/2
scene.add(shadow)
const notice=text=>$('notice').textContent=text
function download(name,content,type='application/octet-stream'){
  const link=document.createElement('a'),url=URL.createObjectURL(new Blob([content],{type}))
  link.href=url;link.download=name;link.click()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}
function bytes(s){return Uint8Array.from(atob(s.split(',').at(-1)),v=>v.charCodeAt(0))}
const paints=data.paints.swatches
const color=key=>'#'+paints[key].map(c=>c.toString(16).padStart(2,'0')).join('')
const sliders={height:['Altura',5,180,'cm'],diameter:['Diámetro',4,160,'cm'],ribs:['Estrías',0,48,'']}
for(const [key,[name,min,max,unit]] of Object.entries(sliders)){
  $('sliders').insertAdjacentHTML('beforeend','<div class="row"><label for="'+key+'">'+name+'</label><output for="'+key+'" id="'+key+'Out"></output></div><input type="range" id="'+key+'" min="'+min+'" max="'+max+'" step="'+(unit ? 0.1 : 1)+'">')
  $(key).oninput=()=>{shape[key]=Number($(key).value);update()}
}
for(const key of Object.keys(paints)){
  const b=document.createElement('button')
  b.style.setProperty('--sw',color(key));b.title=key;b.setAttribute('aria-label',key)
  b.onclick=()=>{shape.paint=key;update(false)}
  $('swatches').append(b)
}
const round=x=>Math.round(x*10)/10
const sample=()=>({kind:'Jarrón',radius:data.profile.radii,height:round(data.profile.height*100),
  diameter:round(data.profile.diameter*100),paint:data.paints.order[0],ribs:24})
const bowl=()=>({kind:'Cuenco',radius:[.4,.42,.45,.52,.64,.73,.79,.84,.88,.91,.94,.96,.98,.99,1,1],height:17,diameter:37,paint:'Olivo',ribs:0})
function profile(state){
  const max=Math.max(...state.radius)
  return state.radius.map((r,i)=>[r/max*state.diameter/200,i/(state.radius.length-1)*state.height/100])
}
function makeMesh(state){
  const path=profile(state),n=state.ribs?Math.max(96,state.ribs*6):96
  const coords=[],indices=[]
  for(let j=0;j<path.length;j++){
    const [r,y]=path[j],weight=Math.min(1,j/4,(path.length-1-j)/4)
    for(let i=0;i<n;i++){
      const a=2*Math.PI*i/n
      const radius=r*(1-.021*weight*(1-Math.cos(a*state.ribs)))
      coords.push(radius*Math.cos(a),y,radius*Math.sin(a))
      const a0=j*n+i,b0=j*n+(i+1)%n
      if(j)indices.push(a0-n,a0,b0,b0,b0-n,a0-n)
    }
  }
  for(const top of [false,true]){
    const pole=coords.length/3,start=top?n*(path.length-1):0
    coords.push(0,top?state.height/100:0,0)
    for(let i=0;i<n;i++){
      const a=start+i,b=start+(i+1)%n
      if(top)indices.push(pole,b,a)
      else indices.push(pole,a,b)
    }
  }
  const geom=new T.BufferGeometry()
  geom.setAttribute('position',new T.Float32BufferAttribute(coords,3))
  geom.setIndex(indices);geom.computeVertexNormals()
  const metal=state.paint==='Latón'
  const mesh=new T.Mesh(geom,new T.MeshStandardMaterial({color:color(state.paint),roughness:metal ? .28 : .47,metalness:metal ? .54 : .03}))
  mesh.name='Pieza'
  return mesh
}
function draw(){
  if(!initialized||!shape||!canvas.clientWidth)return
  if(renderer){renderer.render(scene,camera);return}
  const ctx=canvas.getContext('2d')
  if(!ctx)return
  ctx.clearRect(0,0,canvas.width,canvas.height)
  const path=profile(shape),s=Math.min(canvas.width*.6/shape.diameter,canvas.height*.68/shape.height)*100
  ctx.beginPath()
  for(const side of [1,-1])for(const [r,y] of side===1?path:[...path].reverse())ctx.lineTo(canvas.width/2+r*side*s,canvas.height/2+(shape.height/200-y)*s)
  ctx.fillStyle=color(shape.paint);ctx.fill()
}
function center(){
  const h=shape.height/100,d=shape.diameter/100
  const dist=2.53*Math.max(h,d/Math.min(1,camera.aspect))
  controls.target.set(0,h/2,0)
  camera.position.set(.18*dist,h/2+.22*dist,.958*dist)
  controls.minDistance=dist*.43;controls.maxDistance=dist*3
  controls.update();draw()
}
function resize(){
  const w=canvas.clientWidth,h=canvas.clientHeight
  if(!w||!h||!shape)return
  if(renderer)renderer.setSize(w,h,false)
  else{canvas.width=w;canvas.height=h}
  camera.aspect=w/h;camera.updateProjectionMatrix();center()
}
controls.addEventListener('change',draw)
new ResizeObserver(resize).observe(canvas)
$('home').onclick=center
function update(reset=true){
  if(object){scene.remove(object);object.geometry.dispose();object.material.dispose()}
  object=makeMesh(shape)
  scene.add(object)
  shadow.scale.set(shape.diameter/68,shape.diameter/68,1)
  $('title').textContent=shape.kind+(shape.ribs>0?(shape.kind==='Pieza'?' estriada':' estriado'):'')
  $('dimensions').textContent=shape.height+' × Ø '+shape.diameter+' cm'
  $('kind').textContent=shape.paint+' · 3D'
  for(const [key,[,,,unit]] of Object.entries(sliders)){
    $(key).value=shape[key];$(key+'Out').value=shape[key]+' '+unit
  }
  for(const b of $('swatches').children)b.setAttribute('aria-pressed',String(b.title===shape.paint))
  $('sample').setAttribute('aria-pressed',String(shape.kind==='Jarrón'))
  $('bowl').setAttribute('aria-pressed',String(shape.kind==='Cuenco'))
  notice('')
  data.draft=shape
  storeState()
  if(reset)resize();else draw()
}
function set(next,img){
  shape=next
  $('source').hidden=!img
  if(img)$('source').src=img
  update()
}
$('sample').onclick=()=>set(sample(),data.files['foto.png'])
$('bowl').onclick=()=>set(bowl())
$('save').onclick=()=>download('perfil.json',JSON.stringify(shape),'application/json')
$('open').onclick=()=>$('config').click()
$('config').onchange=async e=>{
  const f=e.target.files[0];e.target.value=''
  if(!f)return
  try{
    if(f.size>16384)throw Error()
    const item=JSON.parse(await f.text())
    validateShape(item)
    set(item)
  }catch{notice('No se pudo abrir el perfil. Usa un JSON guardado en este taller.')}
}
function fromImage(ctx,w,h){
  const a=ctx.getImageData(0,0,w,h).data
  const get=(x,y)=>a.slice(4*(x+y*w),4*(x+y*w)+4)
  const corners=[get(0,0),get(w-1,0),get(0,h-1),get(w-1,h-1)]
  const bg=[0,1,2,3].map(k=>corners.reduce((sum,p)=>sum+p[k],0)/4)
  const rows=[]
  let asym=0
  for(let y=0;y<h;y++){
    let left=w,right=-1,count=0
    for(let x=0;x<w;x++){
      const k=4*(x+y*w)
      if(a[k+3]>127&&(bg[3]<40||Math.hypot(a[k]-bg[0],a[k+1]-bg[1],a[k+2]-bg[2])>52)){
        left=Math.min(left,x);right=x;count++
      }
    }
    if(count>Math.max(3,w*.012)){
      if(!left||right===w-1||!y||y===h-1||count<.72*(right-left+1))asym++
      rows.push({y,width:right-left+1,center:(left+right)*.5})
    }
  }
  const bad=()=>{throw Error('Deja margen y usa una sola pieza simétrica sobre fondo liso.')}
  if(rows.length<h*.16||asym>rows.length*.12||rows.at(-1).y-rows[0].y>rows.length*1.05)bad()
  const max=Math.max(...rows.map(v=>v.width)),avg=rows.reduce((a,b)=>a+b.center,0)/rows.length
  if(rows.some(r=>Math.abs(r.center-avg)>max*.14)||max>w*.96||max<.08*w)bad()
  const radius=Array.from({length:64},(_,i)=>{
    const idx=Math.round((1-i/63)*(rows.length-1))
    const slice=rows.slice(Math.max(idx-2,0),idx+3)
    return slice.reduce((a,b)=>a+b.width,0)/slice.length/max
  })
  return {kind:'Pieza',radius,paint:shape.paint,ribs:0,height:shape.height,diameter:round(Math.max(4,Math.min(160,shape.height*max/rows.length)))}
}
$('photo-button').onclick=()=>$('image').click()
$('image').onchange=async e=>{
  const f=e.target.files[0];e.target.value=''
  if(!f)return
  let bitmap
  try{
    if(!['image/png','image/jpeg','image/webp'].includes(f.type)||f.size>16*1024*1024)throw Error('Usa PNG, JPG o WebP de hasta 16 MB.')
    bitmap=await createImageBitmap(f)
    const factor=512/Math.max(bitmap.width,bitmap.height)
    const el=document.createElement('canvas')
    el.width=Math.max(1,Math.round(bitmap.width*factor));el.height=Math.max(1,Math.round(bitmap.height*factor))
    const ctx=el.getContext('2d')
    ctx.drawImage(bitmap,0,0,el.width,el.height)
    set(fromImage(ctx,el.width,el.height),el.toDataURL())
    notice('Perfil aproximado. Ajusta la altura y el diámetro a las medidas reales.')
  }catch(err){notice(err.message||'La foto no se pudo leer.')}finally{bitmap?.close()}
}
function dxf(model=shape){
  const edge=profile(model),loop=edge.concat([...edge].reverse().map(([r,h])=>[-r,h]))
  const lines=[0,'SECTION',2,'HEADER',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES']
  loop.forEach(([x,y],i)=>{
    const [u,v]=loop[(i+1)%loop.length]
    lines.push(0,'LINE',8,'PERFIL',10,x*1000,20,y*1000,30,0,11,u*1000,21,v*1000,31,0)
  })
  return [...lines,0,'ENDSEC',0,'EOF',''].join('\r\n')
}
const exportGLB=item=>new GLTFExporter().parseAsync(item,{binary:true})
for(const b of host.querySelectorAll('[data-export]'))b.onclick=async()=>{
  const ext=b.dataset.export
  try{
    const item=object.clone()
    item.updateMatrixWorld(true)
    if(ext==='glb')download('pieza-editada.glb',await exportGLB(item),'model/gltf-binary')
    if(ext==='stl'){
      item.rotation.x=Math.PI/2;item.scale.setScalar(1000);item.updateMatrixWorld(true)
      download('pieza-editada.stl',new STLExporter().parse(item,{binary:true}),'model/stl')
    }
    if(ext==='dxf')download('seccion.dxf',dxf(),'application/dxf')
    notice('Exportación preparada · '+ext.toUpperCase())
  }catch{notice('No se pudo exportar. Revisa la pieza.')}
}
$('counts').textContent=data.mesh.faces.toLocaleString('es-MX')+' triángulos · '+round(data.mesh.height_m*100)+' cm de alto. La malla lisa incluye mapas de color, normales y rugosidad. El editor añade estrías opcionales.'
$('regions').textContent=data.zones.boxes.length+' zonas candidatas marcadas en naranja. Confirma las cotas en la planta original.'
for(const b of host.querySelectorAll('[data-file]'))b.onclick=()=>{
  const name=b.dataset.file
  download(name,bytes(data.files[name]),data.files[name].split(';')[0].slice(5))
}

function validateShape(item){
    if(!['Jarrón','Cuenco','Pieza'].includes(item.kind)||!Object.hasOwn(paints,item.paint)||!Number.isInteger(item.ribs)||
        !Array.isArray(item.radius)||item.radius.length<3||item.radius.length>192||!item.radius.every(v=>Number.isFinite(v)&&v>0&&v<=2)||
        !Object.entries(sliders).every(([k,[,low,high]])=>Number.isFinite(item[k])&&item[k]>=low&&item[k]<=high))throw Error()
}

function storeState(){
  try{
    localStorage.setItem(stateKey,JSON.stringify({draft:shape,placements:data.placements}))
  }catch{notice('La sesión es temporal. Guarda el estudio desde Entregar.')}
}
function loadState(){
  try{
    const saved=JSON.parse(localStorage.getItem(stateKey))
    if(!saved)return
    validateShape(saved.draft)
    for(const [id,part] of Object.entries(saved.placements)){
      if(!project.condos.some(u=>String(u.n)===id))throw Error()
      validateShape(part)
    }
    data.draft=saved.draft
    data.placements=saved.placements
  }catch{ /* Unavailable storage or corrupt local draft. Use the portable copy. */ }
}
const release=message=>$('release').textContent=message
function summary(){
  const rows=data.rows
  $('client').textContent=project.proyecto
  const counts=[['disponible','disponibles'],['apartado','apartados'],['vendido','vendidos']]
  $('stock').replaceChildren(...counts.map(([id,label])=>{
    const span=document.createElement('span')
    const total=rows.filter(row=>row.estatus===id).length
    span.textContent=total+' '+(total===1?id:label)
    return span
  }))
  const live=rows.find(r=>r.n===data.selection)
  const price=live.precio?'$'+live.precio.toLocaleString('es-MX')+' MXN':'precio por confirmar'
  $('statusLine').textContent='Condo '+live.n+' · '+live.estatus+' · '+price+'. Objetos en la maqueta · '+(root.dataset.placed||0)+'.'
  $('target').textContent='Condo '+live.n+' seleccionado en Maqueta'
  $('single').textContent='Colocar solo en el condo '+live.n
  $('clear').disabled=!Object.keys(data.placements).length
}
const target=name=>document.querySelector('[data-mode="'+name+'"]')
function show(which){
  root.hidden=which!=='model'
  $('piece').hidden=which!=='edit'
  $('library').hidden=which!=='docs'
  for(const tab of ['edit','model','docs'])$(tab).setAttribute('aria-pressed',String(which===tab))
  if(which!=='docs')$('clip').pause()
  if(which==='edit'){startPreview();resize()}
  if(which==='docs'&&!$('clip').hasAttribute('src')){
    $('stereo').src=data.files['estereo.jpg'];$('clip').src=data.files['giro.mp4'];$('plan').src=data.files['revision.png']
  }
  if(which==='model')window.dispatchEvent(new Event('resize'))
  summary()
  release('')
  window.scrollTo(0,0)
}
for(const tab of ['edit','model','docs'])$(tab).onclick=()=>show(tab)

function readURL(buffer){
  return new Promise((ok,fail)=>{
    const reader=new FileReader()
    reader.onload=()=>ok(reader.result);reader.onerror=fail
    reader.readAsDataURL(new Blob([buffer],{type:'application/octet-stream'}))
  })
}
async function gardenFor(placements){
  const garden=await loads(pristine)
  const anchors=[],cache=new Map()
  garden.traverse(obj=>{if(obj.isMesh&&obj.material.name==='barro')anchors.push(obj)})
  if(anchors.length!==data.garden.instances)throw Error('Anclajes incompletos')
  let count=0
  for(const [index,anchor] of anchors.entries()){
    const pos=anchor.getWorldPosition(new T.Vector3())
    const unit=project.condos.find(u=>u.x[0]<pos.x&&pos.x<u.x[1]&&u.terraza_desde<=-pos.z&&-pos.z<=u.y[0])
    if(!unit)throw Error('Terraza sin identificar')
    const item=placements[unit.n]
    if(!item)continue
    const key=JSON.stringify(item)
    if(!cache.has(key))cache.set(key,makeMesh(item))
    const copy=cache.get(key).clone()
    copy.name='Taller-'+index
    copy.position.copy(pos)
    const r=item.diameter/200
    copy.position.x-=.94
    if(copy.position.x-r<unit.x[0]||copy.position.x+r>unit.x[1]||-pos.z-r<unit.terraza_desde||-pos.z+r>unit.y[0])
      throw Error('La pieza rebasa el borde del condo '+unit.n)
    copy.userData={condo:unit.n,altura_cm:item.height,diametro_cm:item.diameter,acabado:item.paint}
    garden.add(copy)
    count++
  }
  if(Object.keys(placements).length&&!count)throw Error('No hay terrazas para colocar la pieza.')
  return {garden,count}
}
let busy=false
async function apply(placements,focus){
  if(busy)return
  busy=true
  for(const id of ['place','single','clear','archive','saveAll','sceneFile'])$(id).disabled=true
  try{
    const {garden,count}=await gardenFor(placements)
    const updated=count?await readURL(await exportGLB(garden)):pristine
    files['jardin.glb']=updated
    data.gardenModel=garden
    data.version=(data.version||0)+1
    data.placements=placements
    root.dataset.placed=String(count)
    storeState()
    if(focus){
      target('Vista').click()
      show('model')
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
      target('Recorrido').click()
      notice(count?'Piezas colocadas en '+count+' terrazas.':'Se retiraron las piezas del taller.')
    }
  }catch(err){
    notice('No se pudo actualizar el jardín. '+err.message)
    if(!focus)root.dataset.failure='true'
  }finally{
    busy=false
    for(const id of ['place','single','archive','saveAll','sceneFile'])$(id).disabled=false
    summary()
  }
}
function place(all){
  if(shape.height>110||shape.diameter>52){notice('Para el jardín usa hasta 110 cm de altura y 52 cm de diámetro.');return}
  const item=structuredClone(shape)
  const next=all?Object.fromEntries(data.rows.map(u=>[u.n,item])):{...data.placements,[data.selection]:item}
  apply(next,true)
}
$('place').onclick=()=>place(true)
$('single').onclick=()=>place(false)
$('clear').onclick=()=>apply({},true)
function edition(){
  // Copy only the static program template, original assets and the committed state.
  // Never serialize photo previews, runtime UI or dynamically inserted scripts.
  const {scans,profile,paints,mesh,zones,garden,files:assets,placements,selection}=data
  const initial={...data.initial,cover:undefined,project:{...project,condos:data.rows},
    edition:'.'+Array.from(crypto.getRandomValues(new Uint32Array(3))).join('-')}
  initial.extension={...initial.extension,files:{...files,'jardin.glb':pristine}}
  const clean={scans,initial,profile,paints,mesh,zones,garden,files:assets,placements,selection,draft:shape}
  const code=document.getElementById('studio-code'),credits=code.nextSibling
  if(credits?.nodeType!==Node.COMMENT_NODE)throw Error('Faltan avisos')
  const json=JSON.stringify(clean).replaceAll('<','\\u003c')
  return ['<!doctype html><html lang="es-MX"><head><meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Verdugo Digital · 3D</title>',
    document.getElementById('map-style').outerHTML,'</head><body><div id="opening"><img alt="Vista del proyecto" src="',
    data.initial.cover,'"><p>Abriendo la maqueta…</p></div><div id="vd"></div><div id="root"></div>',
    document.getElementById('tools').outerHTML,'<script type="application/json" id="data">',json,'</script>',
    document.getElementById('init').outerHTML,code.outerHTML,'<!--'+credits.textContent+'--></body></html>']
}
data.save=()=>{
  if(busy)return release('Espera a que termine la actualización del jardín.')
  try{
    download('Verdugo-3D.html',new Blob(edition(),{type:'text/html'}),'text/html')
    release('Copia editable preparada. Guárdala de forma privada.')
  }catch(err){release('Error de guardado. '+err.message)}
}
$('saveAll').onclick=data.save
const csv=rows=>'\ufeffCondo,Estatus,Precio_MXN\r\n'+rows.map(r=>[r.n,r.estatus,r.precio??''].join(',')).join('\r\n')+'\r\n'
$('sheet').onclick=()=>download('inventario.csv',csv(data.rows),'text/csv')
async function combined(snapshot){
  const result=new T.Group()
  result.name='Conjunto'
  const building=await loads(data.files['master.glb'])
  building.name='Edificio'
  const garden=await loads(snapshot.garden)
  garden.name='Terrazas'
  const ground=[{ring:project.terreno.poligono,material:'site',z0:-.35,z1:0}]
  for(const {x:[a,b],y:[c,d]} of project.alberca)
    ground.push({material:'pool',ring:[[a,c],[b,c],[b,d],[a,d]],z0:0,z1:.035})
  const base=assemble(ground)
  base.name='Predio'
  result.add(building,base,garden)
  result.userData={unidades:'m',preliminar:true,inventario:snapshot.rows.map(({n,precio,estatus})=>({n,precio,estatus}))}
  return exportGLB(result)
}
async function deliver(full){
  if(busy)return
  const snapshot={rows:structuredClone(data.rows),garden:files['jardin.glb'],draft:structuredClone(shape),
    placements:structuredClone(data.placements)}
  const btns=['archive','sceneFile','saveAll']
  btns.forEach(id=>$(id).disabled=true)
  release('Preparando el conjunto…')
  try{
    const model=await combined(snapshot)
    if(!full)download('conjunto.glb',model,'model/gltf-binary')
    else{
      const piece=makeMesh(snapshot.draft)
      const glb=await exportGLB(piece)
      piece.rotation.x=Math.PI/2;piece.scale.setScalar(1000);piece.updateMatrixWorld(true)
      const stl=new STLExporter().parse(piece,{binary:true})
      const output=archive({
        'conjunto.glb':model,'inventario.csv':csv(snapshot.rows),
        'proyecto.json':JSON.stringify({...project,condos:snapshot.rows},null,2),
        'planta.pdf':bytes(data.files['planta.pdf']),'conjunto.dxf':bytes(data.files['conjunto.dxf']),
        'piezas.json':JSON.stringify(snapshot.placements,null,2),'perfil.json':JSON.stringify(snapshot.draft),
        'pieza.glb':glb,'pieza.stl':stl,'perfil.dxf':dxf(snapshot.draft),
        'LEEME.txt':'Estudio conceptual privado. El conjunto incluye las piezas colocadas y el inventario de prueba. La pieza del editor se entrega también por separado. Los planos de base excluyen la decoración. GLB en metros y pieza STL y perfil DXF en milímetros. Confirma cotas, superficies y precios antes de usar.\n'
      })
      download('Proyecto-3D.zip',output,'application/zip')
    }
    release('Descarga preparada. Revisa los datos antes de compartirlos.')
  }catch(err){release('No fue posible crear la entrega. '+err.message)}
  finally{btns.forEach(id=>$(id).disabled=false)}
}
$('archive').onclick=()=>deliver(true)
$('sceneFile').onclick=()=>deliver(false)
loadState()
set(data.draft||sample(),(!data.draft||data.draft.kind==='Jarrón')?data.files['foto.png']:null)
show('model')
if(!Object.keys(data.placements).length)root.dataset.placed='0'
else apply(data.placements,false)
