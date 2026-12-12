import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {MeshBVH, acceleratedRaycast} from 'three-mesh-bvh'
import {SparkRenderer,SplatFileType,SplatMesh} from '@sparkjsdev/spark'
import {loadBuilding} from '../viewer/building'

const el=(id:string)=>document.getElementById(id)!
const data=JSON.parse(el('assets').textContent!)
const bytes=(id:string)=>Uint8Array.from(atob(data[id]),c=>c.charCodeAt(0))
const text=(id:string,txt:string)=>el(id).textContent=txt
const toggle=(id:string,on:boolean)=>el(id).setAttribute('aria-pressed',String(on))
const canvas=document.querySelector('canvas')!
const report=data.quality

async function init(){
 const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false})
 const scene=new T.Scene()
 scene.background=new T.Color('#e3e7dd')
 const camera=new T.PerspectiveCamera(39,1,.1,300)
 const controls=new OrbitControls(camera,canvas)
 controls.enablePan=false
 controls.minDistance=7
 controls.maxDistance=140
 controls.maxPolarAngle=Math.PI*.48
 const {gltf,tier}=await loadBuilding(renderer,bytes('building').buffer)
 const house=gltf.scene
 house.traverse(n=>{if((n as T.Mesh).isMesh)n.castShadow=true})
 scene.add(house)
 // Separate display plinth between the conceptual footprint and local grade.
 const bounds=new T.Box3().setFromObject(house)
 const size=bounds.getSize(new T.Vector3())
 const plinth=new T.Mesh(new T.BoxGeometry(size.x-.1,2,size.z-.1),
   new T.MeshStandardMaterial({color:0xb5a68c,roughness:1}))
 plinth.position.set(0,-1,-size.z/2)
 plinth.receiveShadow=true
 house.add(plinth)
 const sun=new T.DirectionalLight(0xfff1dd,2.8)
 sun.position.set(-18,34,22)
 sun.castShadow=true
 Object.assign(sun.shadow.camera,{left:-24,right:24,top:24,bottom:-24,near:.5,far:95})
 sun.shadow.mapSize.set(1024,1024)
 sun.shadow.normalBias=.04
 renderer.shadowMap.enabled=true
 scene.add(sun,new T.HemisphereLight(0xfaffff,0xbcb9b1,2.05))
 const terrain=(await new GLTFLoader().parseAsync(bytes('terrain').buffer,'')).scene.children[0] as T.Mesh
 const geo=terrain.geometry
 const p=geo.getAttribute('position')
 const uv=new Float32Array(p.count*2)
 const [x0,y0]=report.lower,[x1,y1]=report.upper
 for(let i=0;i<p.count;i++){
   uv[2*i]=(p.getX(i)-x0)/(x1-x0)
   uv[2*i+1]=(-p.getZ(i)-y0)/(y1-y0)
 }
 geo.setAttribute('uv',new T.BufferAttribute(uv,2))
 geo.computeVertexNormals()
 const map=await new T.TextureLoader().loadAsync('data:image/jpeg;base64,'+data.ortho)
 map.colorSpace=T.SRGBColorSpace
 terrain.material=new T.MeshStandardMaterial({map,roughness:1,color:0xdedcd5})
 terrain.receiveShadow=true
 ;(geo as any).boundsTree=new MeshBVH(geo)
 terrain.raycast=acceleratedRaycast
 scene.add(terrain)
 const box=new T.Box3().setFromObject(terrain)
 const center=box.getCenter(new T.Vector3())
 // Give the open upper surface a skirt for review only. Measurements use the original triangles.
 const skirt=new T.Group()
 const low=box.min.y-1.8
 const bottom=new T.Mesh(new T.BoxGeometry(x1-x0,.15,y1-y0),new T.MeshStandardMaterial({color:0x60534a}))
 bottom.position.set(center.x,low,center.z)
 skirt.add(bottom)
 const [w,h]=report.grid.size
 const edge:number[]=[]
 for(let i=0;i<w-1;i++)edge.push(i)
 for(let j=0;j<h-1;j++)edge.push(j*w+w-1)
 for(let i=w-1;i>0;i--)edge.push((h-1)*w+i)
 for(let j=h-1;j>0;j--)edge.push(j*w)
 const side:number[]=[]
 for(let k=0;k<edge.length;k++){
   const a=new T.Vector3().fromBufferAttribute(p,edge[k])
   const b=new T.Vector3().fromBufferAttribute(p,edge[(k+1)%edge.length])
   const c=new T.Vector3(b.x,low,b.z),d=new T.Vector3(a.x,low,a.z)
   for(const q of [a,b,c,a,c,d]) side.push(...q.toArray())
 }
 const walls=new T.BufferGeometry()
 walls.setAttribute('position',new T.Float32BufferAttribute(side,3))
 walls.computeVertexNormals()
 skirt.add(new T.Mesh(walls,new T.MeshStandardMaterial({color:0x947a61,side:T.DoubleSide})))
 scene.add(skirt)
 let spark:SparkRenderer|undefined, cloud:SplatMesh|undefined, measuring=false
 let queued=false
 function draw(){
   if(queued)return
   queued=true
   requestAnimationFrame(()=>{queued=false; renderer.render(scene,camera)})
 }
 function resize(){
   camera.aspect=canvas.clientWidth/canvas.clientHeight
   renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
   camera.updateProjectionMatrix()
   draw()
 }
 function home(){
   controls.target.set(center.x,measuring?0:3.6,center.z)
   const d=(measuring?39:37)/Math.min(1,camera.aspect)
   camera.position.copy(controls.target).addScaledVector(
     (measuring?new T.Vector3(0,1,.00001):new T.Vector3(-.56,.67,1)).normalize(),d*(measuring?1.61:1.8))
   controls.update()
   draw()
 }
 window.addEventListener('resize',()=>{resize();home()})
 controls.addEventListener('change',draw)
 resize()
 home()
 const markers=new T.Group()
 scene.add(markers)
 const points:T.Vector3[]=[]
 const ray=new T.Raycaster()
 ;(ray as any).firstHitOnly=true
 function clear(){
   for(const n of markers.children as T.Mesh[]){
     n.geometry.dispose()
     ;(n.material as T.Material).dispose()
   }
   markers.clear()
   points.length=0
   document.querySelector('aside')!.hidden=true
   draw()
 }
 function help(){
   text('tip',measuring?'Toca dos puntos para medir la distancia recta y el desnivel.':
     terrain.visible?'Gira con un dedo y acerca con dos. Activa Medir para consultar el terreno.':
     data.colorFit?'Color ajustado en CPU con las vistas del video. La geometría proviene de la malla.':
     'Gaussianas calculadas a partir de la malla. Vista preliminar sin entrenamiento de IA.')
 }
 function houseLayer(show:boolean){
   house.visible=show
   toggle('house',show)
   draw()
 }
 function surface(showMesh:boolean){
   terrain.visible=skirt.visible=showMesh
   if(cloud) cloud.visible=!showMesh
   if(spark) spark.visible=!showMesh
   toggle('mesh',showMesh)
   toggle('sog',!showMesh)
   help()
   draw()
 }
 let previous=true
 function measure(on:boolean){
   if(measuring===on)return
   measuring=on
   if(on)previous=house.visible
   toggle('measure',on)
   text('measure',on?'Terminar':'Medir')
   ;(el('house') as HTMLButtonElement).disabled=on
   controls.enableRotate=!on
   if(on) surface(true)
   houseLayer(on?false:previous)
   clear()
   home()
   help()
 }
 let down:T.Vector2|undefined
 canvas.addEventListener('pointerdown',e=>{down=e.isPrimary?new T.Vector2(e.clientX,e.clientY):undefined})
 canvas.addEventListener('pointerup',e=>{
   if(!measuring||!down||!e.isPrimary||down.distanceTo(new T.Vector2(e.clientX,e.clientY))>7)return
   const rect=canvas.getBoundingClientRect()
   ray.setFromCamera(new T.Vector2((e.clientX-rect.left)*2/rect.width-1,1-(e.clientY-rect.top)*2/rect.height),camera)
   const hit=ray.intersectObject(terrain,false)[0]
   if(!hit){text('tip','Toca dentro del contorno del terreno.');return}
   if(points.length===2)clear()
   const q=hit.point
   points.push(q)
   const dot=new T.Mesh(new T.SphereGeometry(.47,16,12),new T.MeshBasicMaterial({color:0xf14e08,depthTest:false}))
   dot.position.copy(q)
   dot.renderOrder=11
   markers.add(dot)
   document.querySelector('aside')!.hidden=false
   text('reading','A · '+q.y.toFixed(2)+' m de altura local')
   text('dz','Selecciona el punto B')
   if(points.length===2){
     const [a,b]=points
     const bar=new T.Mesh(new T.CylinderGeometry(.085,.085,a.distanceTo(b),8),
       new T.MeshBasicMaterial({color:0xff570c,depthTest:false}))
     bar.position.lerpVectors(a,b,.5)
     bar.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),b.clone().sub(a).normalize())
     bar.renderOrder=10
     markers.add(bar)
     text('reading','Distancia · '+a.distanceTo(b).toFixed(2)+' m')
     text('dz','Desnivel · '+(b.y-a.y).toFixed(2)+' m')
     text('tip','Toca otro punto para iniciar una nueva medición.')
   }
   draw()
 })
 el('measure').onclick=()=>measure(!measuring)
 el('start').onclick=()=>{clear();home();help()}
 el('house').onclick=()=>houseLayer(!house.visible)
 el('mesh').onclick=()=>{measure(false);surface(true)}
 el('sog').onclick=async()=>{
   measure(false)
   if(!cloud){
     const button=el('sog') as HTMLButtonElement
     button.disabled=true
     text('tip','Abriendo la nube de gaussianas…')
     try{
       spark=new SparkRenderer({renderer,onDirty:draw})
       scene.add(spark)
       cloud=new SplatMesh({fileBytes:bytes('sog'),fileName:'terreno.sog',fileType:SplatFileType.PCSOGSZIP})
       await cloud.initialized
       scene.add(cloud)
       canvas.dataset.splats=String(cloud.splats?.getNumSplats()??cloud.packedSplats?.getNumSplats())
     }catch(err){
       console.error(err)
       cloud=undefined
       text('tip','El dispositivo no pudo cargar las gaussianas. Sigue disponible la malla.')
       return
     }finally{button.disabled=false}
   }
   surface(false)
 }
 text('area',report.mesh.surface_area_m2.toFixed(1)+' m²')
 text('rise',(report.elevation_range_m[1]-report.elevation_range_m[0]).toFixed(2)+' m')
 text('views',report.registered+' / '+report.views)
 if(!report.synthetic){
   text('lab','Levantamiento preliminar')
   text('scope','Medidas aproximadas. Verifica los controles antes de usar las cotas.')
   document.querySelector('h1')!.textContent='Relieve local'
 }
 ;(el('download') as HTMLAnchorElement).href='data:model/gltf-binary;base64,'+data.terrain
 document.querySelectorAll('button').forEach(b=>b.disabled=false)
 canvas.dataset.fit=String(!!data.colorFit)
 canvas.dataset.ready='true'
 canvas.dataset.tier=String(tier)
 help()
}
init().catch(error=>{console.error(error);text('tip','No se pudo abrir la escena. Usa un navegador con WebGL 2.')})
