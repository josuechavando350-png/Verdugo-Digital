import {h,Fragment} from 'preact'
import {useEffect,useRef,useState} from 'preact/hooks'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {SplatMesh,SparkRenderer,SplatFileType} from '@sparkjsdev/spark'
import Lenis from 'lenis'
import {assemble} from '../design/geometry'

const {extension:lab,project:p,solids}=(window as any).INITIAL
const {stops,field,plot}=lab.walk
const plus=lab.plus
const pad=i=>String(i).padStart(2,'0')
const index=n=>stops.findIndex(s=>s.n===n)
const byteArray=name=>Uint8Array.from(atob(lab.files[name].split(',')[1]),c=>c.charCodeAt(0))

function scene(canvas,showField,pick){
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true})
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5))
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFSoftShadowMap
  const world=new T.Scene()
  world.fog=new T.Fog(0xeae5d5,62,160)
  const cam=new T.PerspectiveCamera(showField?38:42,1,.1,600)
  const controls=new OrbitControls(cam,canvas)
  controls.enabled=showField
  controls.maxPolarAngle=1.47
  controls.enablePan=false
  controls.minDistance=7
  controls.maxDistance=180
  const sun=new T.DirectionalLight(0xffecd5,3.5)
  const sky=new T.HemisphereLight(0xf4fbff,0xffe4c9,1.95)
  const w=p.terreno.frente,d=Math.max(...plot.map(pt=>pt[1]))
  const center=new T.Vector3(w*.5,2,-d*.5)
  sun.target.position.copy(center)
  sun.position.copy(center).add(new T.Vector3(-26,32,21))
  sun.castShadow=true
  const span=Math.hypot(w,d)*.62
  Object.assign(sun.shadow.camera,{left:-span,right:span,top:span,bottom:-span,near:.1,far:145})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.mapSize.set(1024,1024)
  sun.shadow.normalBias=.02
  sun.shadow.bias=-.00017
  world.add(sun,sun.target,sky)
  const house=new T.Group()
  const datum=showField?field.level:0
  house.position.y=datum
  const foundation=assemble([{ring:plot,material:'site',z0:showField?field.range[0]-datum-.04:-.35,z1:0}])
  house.add(foundation)
  for(const {x:[a,b],y:[c,d]} of p.alberca)
    house.add(assemble([{material:'pool',ring:[[a,c],[b,c],[b,d],[a,d]],z0:0,z1:.035}]))
  const units=new Map<number,T.Group>()
  const blades=[],moving=new Set(plus?.motion.banks.flatMap(b=>b.indices)??[])
  // One draw call per bank. Rotate every slat about its own vertical centerline.
  function prepareBank(bank){
    const pieces=bank.indices.map(i=>solids[i])
    const mesh=assemble(pieces).children[0] as T.Mesh
    const positions=mesh.geometry.getAttribute('position')
    const stride=positions.count/pieces.length
    if(stride!==36)throw Error('Se esperaba una lama prismática')
    const original=positions.array.slice()
    blades.push(frame=>{
      const angle=plus.motion.angles[Math.min(frame,bank.limit)]*Math.PI/180
      const s=Math.sin(angle),c=Math.cos(angle)
      pieces.forEach(({ring},j)=>{
        const x=(ring[0][0]+ring[2][0])/2,z=-(ring[0][1]+ring[2][1])/2
        for(let k=j*stride;k<(j+1)*stride;k++){
          const u=original[3*k]-x,v=original[3*k+2]-z
          positions.setX(k,x+u*c+v*s)
          positions.setZ(k,z-u*s+v*c)
        }
      })
      mesh.geometry.computeVertexNormals()
      positions.needsUpdate=true
    })
    return mesh
  }
  function turn(frame){
    blades.forEach(set=>set(frame))
    canvas.dataset.blades=String(frame)
    draw()
  }
  for(const num of [0,...stops.map(s=>s.n)]){
    const group=assemble(solids.filter((piece,i)=>piece.n===num&&(showField||!moving.has(i))))
    if(plus&&!showField)for(const bank of plus.motion.banks)if(bank.n===num)group.add(prepareBank(bank))
    for(const child of group.children as T.Mesh[]){
      child.userData.n=num
      child.material=(child.material as T.Material).clone()
    }
    units.set(num,group)
    house.add(group)
  }
  world.add(house)
  if(!showField){
    const shore=assemble([
      {material:'rock',ring:[[-60,-3],[w+60,-3],[w+60,d+85],[-60,d+85]],z0:-1,z1:-.37},
      {material:'pool',ring:[[-60,-65],[w+60,-65],[w+60,-3],[-60,-3]],z0:-.95,z1:-.44}])
    const sand=new T.TextureLoader().load(lab.sand,()=>draw())
    sand.colorSpace=T.SRGBColorSpace
    sand.wrapS=sand.wrapT=T.RepeatWrapping
    sand.repeat.set(.25,.25)
    for(const child of shore.children as any[])if(child.material.name==='rock'){
      child.material=child.material.clone()
      child.material.color.setHex(0xffeed6)
      if(plus)child.material.emissive.setHex(0x554a3b)
      child.material.map=sand
      child.userData.sand=true
    }
    house.add(shore)
  }
  let disposed=false,frame=0,terrain,cloud,spark,mark,garden
  const render=()=>{if(!disposed)renderer.render(world,cam)}
  const draw=()=>{if(!frame&&!disposed)frame=requestAnimationFrame(()=>{frame=0;render()})}
  controls.addEventListener('change',draw)
  const ray=new T.Raycaster(),down=new T.Vector2()
  function start(e){down.set(e.clientX,e.clientY)}
  function end(e){
    if(!house.visible||down.distanceTo(new T.Vector2(e.clientX,e.clientY))>6)return
    const r=canvas.getBoundingClientRect()
    ray.setFromCamera(new T.Vector2(2*(e.clientX-r.x)/r.width-1,1-2*(e.clientY-r.y)/r.height),cam)
    const n=ray.intersectObject(house,true)[0]?.object.userData.n
    if(n)pick(n)
  }
  canvas.addEventListener('pointerdown',start)
  canvas.addEventListener('pointerup',end)
  let position=0
  function travel(t){
    position=Math.max(0,Math.min(t,stops.length-1))
    const i=Math.floor(position),a=stops[i],b=stops[Math.min(i+1,stops.length-1)]
    const blend=position-i
    if(plus){
      const {frames,steps}=plus.track
      const k=position*steps,j=Math.floor(k),left=frames[j],right=frames[Math.min(j+1,frames.length-1)]
      cam.position.fromArray(left).lerp(new T.Vector3().fromArray(right),k-j)
      cam.quaternion.fromArray(left,3).slerp(new T.Quaternion().fromArray(right,3),k-j)
      canvas.dataset.frame=String(j)
    }else{
      cam.position.fromArray(a.pose.position).lerp(new T.Vector3().fromArray(b.pose.position),blend)
      cam.quaternion.fromArray(a.pose.rotation).slerp(new T.Quaternion().fromArray(b.pose.rotation),blend)
    }
    canvas.dataset.position=position.toFixed(3)
    draw()
  }
  function home(){
    if(showField){
      controls.target.copy(center)
      cam.position.copy(center).add(new T.Vector3(.32,.75,1).multiplyScalar(Math.max(w,d)*1.43))
      controls.update()
    }else travel(position)
  }
  function resize(){
    if(!canvas.clientWidth||!canvas.clientHeight)return
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
    cam.aspect=canvas.clientWidth/canvas.clientHeight
    cam.updateProjectionMatrix()
    draw()
  }
  const observer=new ResizeObserver(resize)
  observer.observe(canvas)
  resize();home()
  function lighting(day,hour,planted){
    if(!plus||showField)return
    const [east,north,up]=plus.sun.samples[day][hour]
    const altitude=Math.min(1,Math.max(0,up))
    sun.position.copy(center).addScaledVector(new T.Vector3(east,up,-north),span*2.2)
    sun.shadow.camera.far=span*4
    sun.shadow.camera.updateProjectionMatrix()
    sun.intensity=up>0?1.1+2.5*Math.sqrt(altitude):0
    sun.color.setHex(0xffad70).lerp(new T.Color(0xfff5dc),Math.min(1,altitude*1.5))
    sky.intensity=.72+altitude*1.28
    canvas.style.background=altitude<.28?'linear-gradient(#83a1ad,#ffca98 68%,#72a2a1)':''
    if(garden)garden.visible=planted
    canvas.dataset.sun=day+'-'+hour
    draw()
  }
  async function load(){
    if(plus){
      garden=(await new GLTFLoader().parseAsync(byteArray('jardin.glb').buffer,'')).scene
      if(disposed)return
      garden.traverse(o=>{
        if(o.isMesh){
          o.castShadow=true;o.receiveShadow=true
          if(showField&&o.name.startsWith('concept-'))o.visible=false
        }
      })
      house.add(garden)
      canvas.dataset.garden=String(plus.garden.instances)
      draw()
    }
    if(!showField)return
    terrain=(await new GLTFLoader().parseAsync(byteArray('terreno.glb').buffer,'')).scene
    if(disposed)return
    terrain.traverse(obj=>{
      if(obj.isMesh){
        const geo=obj.geometry,points=geo.attributes.position
        if(points.count!==field.samples)throw Error('La malla no corresponde a la nube')
        const [[x0,y0],[x1,y1]]=field.bounds,uv=new Float32Array(2*points.count)
        for(let i=0;i<points.count;i++){
          uv[2*i]=(points.getX(i)-x0)/(x1-x0)
          uv[2*i+1]=(-points.getZ(i)-y0)/(y1-y0)
        }
        geo.setAttribute('uv',new T.BufferAttribute(uv,2))
        geo.computeVertexNormals()
        const map=new T.TextureLoader().load(lab.ortho,draw)
        map.colorSpace=T.SRGBColorSpace
        obj.material.dispose()
        obj.material=new T.MeshStandardMaterial({map,roughness:1})
        obj.receiveShadow=true
      }
    })
    const line=new T.BufferGeometry().setFromPoints(plot.map(([x,y])=>new T.Vector3(x,datum+.025,-y)))
    mark=new T.LineLoop(line,new T.LineBasicMaterial({color:0xbc642d}))
    world.add(terrain,mark)
    canvas.dataset.samples=String(field.samples)
    draw()
  }
  async function layer(points){
    if(!terrain)throw Error('Sin terreno')
    if(points&&!cloud){
      spark=new SparkRenderer({renderer,onDirty:draw})
      world.add(spark)
      const data=new SplatMesh({fileBytes:byteArray('color.sog'),fileName:'color.sog',fileType:SplatFileType.PCSOGSZIP})
      await data.initialized
      if(disposed){data.dispose();return}
      const count=data.splats?.getNumSplats()??data.packedSplats?.getNumSplats()
      if(count!==field.samples)throw Error('Nube incompleta')
      canvas.dataset.splats=String(count)
      cloud=data
      world.add(cloud)
    }
    terrain.visible=!points
    if(cloud)cloud.visible=spark.visible=points
    draw()
  }
  function focus(n){
    units.forEach((group,k)=>group.children.forEach((obj:any)=>{
      obj.material.emissive.setHex(k===n?(showField?0x804018:0x291509):0)
    }))
    canvas.dataset.focus=String(n)
    draw()
  }
  return {focus,travel,lighting,turn,home,load,layer,render,building(show){house.visible=show;draw()},destroy(){
    disposed=true;observer.disconnect();controls.dispose();cancelAnimationFrame(frame)
    canvas.removeEventListener('pointerdown',start);canvas.removeEventListener('pointerup',end)
    cloud?.dispose();spark?.dispose()
    garden?.traverse(obj=>obj.material?.dispose())
    for(const tree of [house,terrain,mark])tree?.traverse(obj=>{
      obj.geometry?.dispose()
      if(obj.userData.n!==undefined||tree!==house)obj.material?.dispose()
      if(tree===terrain||obj.userData.sand)obj.material?.map?.dispose()
      if(obj.userData.sand)obj.material.dispose()
    })
    renderer.dispose()
  }}
}

export function Journey({n,pick,rows,showField,price}){
  const canvas=useRef(null),bar=useRef(null),content=useRef(null),view=useRef(null)
  const [slats,turn]=useState(0)
  const [day,setDay]=useState(2),[hour,setHour]=useState(39),[plants,setPlants]=useState(true)
  const active=useRef(pick),scroll=useRef(null),current=useRef(n)
  active.current=pick
  const [error,fail]=useState(''),[busy,wait]=useState(true),[points,change]=useState(false),[model,show]=useState(true)
  const item=rows.find(r=>r.n===n)
  const offset=index(n)
  useEffect(()=>{
    let v,lenis,done=false
    try{
      v=scene(canvas.current,showField,k=>active.current(k))
      view.current=v
      v.focus(n)
      v.load().then(()=>{if(!done)wait(false)}).catch(()=>fail('No se pudo abrir la malla. Prueba Planta.'))
      if(!showField){
        const wrapper=bar.current
        lenis=new Lenis({wrapper,content:content.current,orientation:'horizontal',gestureOrientation:'both',
          autoRaf:true,smoothWheel:true,lerp:.16,overscroll:false})
        scroll.current=lenis
        lenis.on('scroll',({scroll:x})=>{
          const t=Math.min(stops.length-1,Math.max(0,x/step))
          v.travel(t)
          const k=stops[Math.round(t)].n
          if(current.current!==k){current.current=k;active.current(k)}
        })
        lenis.resize()
        lenis.scrollTo(offset*step,{immediate:true})
        v.travel(offset)
      }
    }catch{fail('No se pudo iniciar WebGL. Usa Planta o Vista.')}
    return ()=>{done=true;lenis?.destroy();v?.destroy()}
  },[])
  useEffect(()=>{
    view.current?.focus(n)
    if(current.current!==n){
      current.current=n
      scroll.current?.scrollTo(index(n)*step,{immediate:true,force:true})
      if(!showField)view.current?.travel(index(n))
    }
  },[n])
  useEffect(()=>{view.current?.lighting(day,hour,plants)},[day,hour,plants,busy])
  useEffect(()=>{if(plus&&!showField)view.current?.turn(slats)},[slats])
  const step=110
  async function toggle(){
    wait(true)
    try{await view.current.layer(!points);change(!points)}
    catch{fail('Este dispositivo no abrió la nube. Puedes seguir con la malla.')}
    finally{wait(false)}
  }
  const move=dir=>{
    const target=(offset+dir)*step
    scroll.current?.scrollTo(target,{duration:matchMedia('(prefers-reduced-motion: reduce)').matches?.01:.58})
  }
  return <><figure class="journey">
    <canvas ref={canvas} aria-label={showField?'Terreno y conjunto':'Recorrido de las fachadas'}/>
    <div id="live-unit" class={item.estatus} data-id={n}><i class="dot"/>{pad(n)} · {item.estatus} · {price}</div>
    {error&&<span role="alert">{error}</span>}
    {showField?<div class="layers">
      <button id="cloud" disabled={busy} aria-pressed={points} onClick={toggle}>{busy?'Cargando…':points?'Ver malla':'Ver nube'}</button>
      <button id="house" aria-pressed={model} onClick={()=>{view.current?.building(!model);show(!model)}}>Edificio</button>
      <button onClick={()=>view.current?.home()}>Centrar</button>
    </div>:<div class="rail">
      <button id="previous" aria-label="Unidad anterior" disabled={!offset} onClick={()=>move(-1)}>‹</button>
      <div class="strip" ref={bar} aria-label="Desplaza para viajar" tabIndex={0}>
        <div ref={content} style={{width:'calc(100% + '+((stops.length-1)*step)+'px)'}}>
          {stops.map((s,i)=><button data-stop={s.n} style={{left:'calc((100% - '+((stops.length-1)*step)+'px)/2 + '+(i*step)+'px)'}}
             aria-pressed={n===s.n} onClick={()=>pick(s.n)}>Condo {pad(s.n)}</button>)}
        </div>
      </div>
      <button id="next" aria-label="Unidad siguiente" disabled={offset===stops.length-1} onClick={()=>move(1)}>›</button>
    </div>}
  </figure>
  {!showField&&plus&&<section id="solar">
    <div class="solarHead">
      <b>Sol en terraza · {pad(n)}</b>
      <button id="plants" disabled={busy} aria-pressed={plants} onClick={()=>setPlants(!plants)}>Jardín</button>
    </div>
    <div class="season">{['20 mar','21 jun','21 dic'].map((label,i)=>
      <button data-season={i} aria-pressed={day===i} onClick={()=>setDay(i)}>{label}</button>)}</div>
    <label><span>{pad(6+Math.floor(hour/4))}:{pad(7+15*(hour%4))}</span>
      <input id="hour" type="range" min="0" max="51" value={hour} aria-label="Hora local"
        onInput={e=>setHour(Number(e.currentTarget.value))}/></label>
    <div class="hours">{plus.sun.units[n].map((hours,i)=><div><small>Nivel {i+1}</small>
      <strong>{hours[day].toFixed(1)} h</strong>
      <i style={{width:(hours[day]/13*100)+'%'}}/></div>)}</div>
    <p>Sol directo estimado de 6 a 19 h. Promedio de nueve puntos por nivel, cada 15 minutos. El control cambia la luz de la vista. El total diario usa la arquitectura original con celosías fijas.</p>
    <p>Norte supuesto hacia el fondo. Jardín ilustrativo. Sin clima, entorno real ni validación en sitio.</p>
    <details id="fins"><summary>Simular giro de celosías</summary>
      <label><span>{(slats/plus.motion.hz).toFixed(2)} s</span>
        <input id="slats" type="range" min="0" max={plus.motion.angles.length-1} value={slats}
          aria-label="Tiempo del giro de prueba" onInput={e=>turn(Number(e.currentTarget.value))}/></label>
      <div class="hours">{plus.motion.banks.filter(b=>b.n===n).map(b=><div>
        <small>Nivel {b.level}</small><strong>{plus.motion.angles[Math.min(slats,b.limit)].toFixed(1)}°</strong>
        <small>{slats>b.limit?'Tope virtual':'En rango'}</small></div>)}</div>
      <p>Ensayo de 0 a 60° en dos segundos. Cada grupo se detiene en la última posición muestreada antes de un cruce con la geometría. Herrajes y holguras por confirmar.</p>
    </details>
  </section>}
  </>
}

export function FieldNote({n}){
  const u=stops[index(n)]
  const [x,y,w,ph]=u.patch.rect
  return <div class="inspection">
    <div class="patch" role="img" aria-label="Ortofoto alrededor del centro" style={{width:w,height:ph,
       backgroundImage:'url('+lab.atlas+')',backgroundPosition:'-'+x+'px -'+y+'px'}}/>
    <b>{field.synthetic?'Terreno simulado':'Captura pendiente de validación'}</b>
    <p>{field.views} vistas · {field.samples.toLocaleString('es-MX')} muestras · Cota en el centro de {pad(n)} ≈ {u.height.toFixed(2)} m.</p>
    <p>Pendiente media de {u.patch.degrees.toFixed(1)}° en la ventana central de {u.patch.plan_m2.toFixed(1)} m². Mediana del terreno completo ≈ {field.median.toFixed(2)} m.</p>
    <p>Plataforma de exhibición elevada a {field.level.toFixed(2)} m para ver el edificio completo. Oculta el edificio para revisar la superficie original. El terreno y las cotas requieren verificación en sitio.</p></div>
}
