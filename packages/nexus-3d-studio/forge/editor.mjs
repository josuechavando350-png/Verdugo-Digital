import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js'
import {STLExporter} from 'three/addons/exporters/STLExporter.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
const $=id=>document.getElementById(id), data=JSON.parse($('data').textContent)
$('data').remove()
const canvas=$('viewport'),scene=new T.Scene(),camera=new T.PerspectiveCamera(32,1,.001,100)
const controls=new OrbitControls(camera,canvas)
controls.enablePan=false
controls.maxPolarAngle=Math.PI*.83
let renderer,shape,object,shadow,original
try{
  renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.toneMapping=T.ACESFilmicToneMapping
  renderer.toneMappingExposure=1.05
}catch{
  $('guide').textContent='Vista plana · WebGL no disponible'
  $('home').hidden=true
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
  if(!shape||!canvas.clientWidth)return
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
    if(!['Jarrón','Cuenco','Pieza'].includes(item.kind)||!Object.hasOwn(paints,item.paint)||!Number.isInteger(item.ribs)||
        !Array.isArray(item.radius)||item.radius.length<3||item.radius.length>192||!item.radius.every(v=>Number.isFinite(v)&&v>0&&v<=2)||
        !Object.entries(sliders).every(([k,[,low,high]])=>Number.isFinite(item[k])&&item[k]>=low&&item[k]<=high))throw Error()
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
$('upload').onclick=()=>$('image').click()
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
function dxf(){
  const edge=profile(shape),loop=edge.concat([...edge].reverse().map(([r,h])=>[-r,h]))
  const lines=[0,'SECTION',2,'HEADER',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES']
  loop.forEach(([x,y],i)=>{
    const [u,v]=loop[(i+1)%loop.length]
    lines.push(0,'LINE',8,'PERFIL',10,x*1000,20,y*1000,30,0,11,u*1000,21,v*1000,31,0)
  })
  return [...lines,0,'ENDSEC',0,'EOF',''].join('\r\n')
}
const exportGLB=item=>new GLTFExporter().parseAsync(item,{binary:true})
for(const b of document.querySelectorAll('[data-export]'))b.onclick=async()=>{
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
const frame=$('project')
let loaded
function show(which){
  for(const [id,tab] of [['piece','edit'],['project','model'],['library','docs']]){
    $(id).hidden=tab!==which
    $(tab).setAttribute('aria-pressed',String(tab===which))
  }
  if(which!=='docs')$('clip').pause()
  if(which==='model'&&!loaded){
    loaded=new Promise(resolve=>{
      frame.addEventListener('load',()=>resolve(frame.contentWindow),{once:true})
      frame.srcdoc=new TextDecoder().decode(bytes(data.html))
      delete data.html
    })
  }
  window.scrollTo(0,0)
}
for(const tab of ['edit','model','docs'])$(tab).onclick=()=>show(tab)
$('place').onclick=async()=>{
  if(shape.height>110||shape.diameter>52){notice('Para el jardín usa hasta 110 cm de altura y 52 cm de diámetro.');return}
  const item=object.clone()
  $('place').disabled=true
  try{
    show('model')
    const app=await loaded
    const files=app.INITIAL.extension.files
    original??=files['jardin.glb']
    const garden=(await new GLTFLoader().parseAsync(bytes(original).buffer,'')).scene
    const anchors=[]
    garden.traverse(obj=>{if(obj.isMesh&&obj.material.name==='barro')anchors.push(obj)})
    if(anchors.length!==data.garden.instances)throw Error('Anclajes incompletos')
    for(const [index,anchor] of anchors.entries()){
      const copy=item.clone()
      copy.name='Taller-'+index
      anchor.getWorldPosition(copy.position)
      copy.position.x-=.94
      garden.add(copy)
    }
    const result=await exportGLB(garden)
    const url=await new Promise((ok,fail)=>{
      const r=new FileReader()
      r.onload=()=>ok(r.result);r.onerror=fail
      r.readAsDataURL(new Blob([result],{type:'application/octet-stream'}))
    })
    const target=name=>app.document.querySelector('[data-mode="'+name+'"]')
    target('Vista').click()
    files['jardin.glb']=url
    frame.dataset.placed=String(anchors.length)
    await new Promise(resolve=>setTimeout(resolve,60))
    target('Recorrido').click()
    notice('Pieza colocada en '+anchors.length+' terrazas. Vuelve a colocarla después de editar.')
  }catch(err){
    show('edit');notice('No se pudo integrar la pieza. '+err.message)
  }finally{$('place').disabled=false}
}
$('counts').textContent=data.mesh.faces.toLocaleString('es-MX')+' triángulos · '+round(data.mesh.height_m*100)+' cm de alto. La malla lisa incluye mapas de color, normales y rugosidad. El editor añade estrías opcionales.'
$('regions').textContent=data.zones.boxes.length+' zonas candidatas marcadas en naranja. Confirma las cotas en la planta original.'
$('stereo').src=data.files['estereo.jpg'];$('clip').src=data.files['giro.mp4'];$('plan').src=data.files['revision.png']
for(const b of document.querySelectorAll('[data-file]'))b.onclick=()=>{
  const name=b.dataset.file
  download(name,bytes(data.files[name]),data.files[name].split(';')[0].slice(5))
}
set(sample(),data.files['foto.png'])
