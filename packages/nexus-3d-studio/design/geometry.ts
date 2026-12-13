import * as T from 'three'
import earcut from 'earcut'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {STLExporter} from 'three/examples/jsm/exporters/STLExporter.js'

const mats:Record<string,T.MeshStandardMaterial>={}
const scans=(window as any).SCANS
let redraw=()=>{}
for(const [name,color] of Object.entries({stucco:0xfffcf7,timber:0xd98d58,rock:0xcfbfb0,
  pool:0x229d9c,site:0xeee5cc,bronze:0x493d32,glass:0x31505a,rail:0x668889})){
  const rail=name==='rail'
  const map=scans[name]?new T.TextureLoader().load(scans[name],()=>redraw()):null
  if(map){
    map.wrapS=map.wrapT=T.RepeatWrapping
    map.colorSpace=T.SRGBColorSpace
    map.anisotropy=2
  }
  mats[name]=new T.MeshStandardMaterial({name,map,color,roughness:name==='glass'?.22:.69,
    transparent:rail,depthWrite:!rail,opacity:rail?.36:1,side:rail?T.DoubleSide:T.FrontSide})
}
type Pair=[number,number]
type Part={material:string,ring:Pair[],z0:number,z1:number}
export function assemble(solids:Part[]){
  const buffers=new Map<string,{points:number[],uv:number[]}>()
  for(const {material,ring,z0,z1} of solids){
    if(!buffers.has(material))buffers.set(material,{points:[],uv:[]})
    const {points,uv}=buffers.get(material)!
    const push=(i:number,z:number,axis=0)=>{
      const [x,y]=ring[i]
      points.push(x,z,-y)
      uv.push((axis===2?y:x)/2.6,(axis===0?y:z)/2.6)
    }
    const cap=earcut(ring.flat())
    if(cap.length!==(ring.length-2)*3)throw Error('No se pudo cerrar la losa.')
    for(let i=0;i<cap.length;i+=3){
      push(cap[i],z1);push(cap[i+1],z1);push(cap[i+2],z1)
      push(cap[i+2],z0);push(cap[i+1],z0);push(cap[i],z0)
    }
    for(let i=0;i<ring.length;i++){
      const j=(i+1)%ring.length, axis=ring[i][0]===ring[j][0]?2:1
      push(i,z0,axis);push(j,z0,axis);push(j,z1,axis)
      push(i,z0,axis);push(j,z1,axis);push(i,z1,axis)
    }
  }
  const model=new T.Group()
  for(const [key,data] of buffers){
    const geom=new T.BufferGeometry()
    geom.setAttribute('position',new T.Float32BufferAttribute(data.points,3))
    geom.setAttribute('uv',new T.Float32BufferAttribute(data.uv,2))
    geom.computeVertexNormals()
    const piece=new T.Mesh(geom,mats[key])
    piece.name=key
    piece.castShadow=key!=='rail'
    piece.receiveShadow=true
    model.add(piece)
  }
  return model
}
export async function binary(model:T.Group,kind:string){
  if(kind==='stl'){
    const copy=model.clone()
    copy.scale.setScalar(1000)
    copy.rotation.x=Math.PI/2
    copy.updateMatrixWorld()
    return new STLExporter().parse(copy,{binary:true})
  }
  await Promise.all(Object.values(mats).filter(m=>m.map).map(m=>m.map!.image.decode()))
  // Clamp neither the repeat nor the UV coordinates when exporting.
  return await new GLTFExporter().parseAsync(model,{binary:true,onlyVisible:true}) as ArrayBuffer
}
export function stage(canvas:HTMLCanvasElement,onSelect?:(n:number)=>void,effects?:Function){
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  const world=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.1,350)
  const controls=new OrbitControls(cam,canvas)
  controls.enablePan=false
  controls.minZoom=.45;controls.maxZoom=5
  controls.maxPolarAngle=Math.PI*.492
  const sun=new T.DirectionalLight(0xffedd3,3.15)
  sun.castShadow=true
  sun.shadow.mapSize.set(1536,1536)
  Object.assign(sun.shadow.camera,{left:-32,right:32,top:32,bottom:-32,near:.1,far:150})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias=.016
  sun.shadow.bias=-.00015
  world.add(new T.HemisphereLight(0xf5fbff,0xfff2df,1.83),sun,sun.target)
  const ground=new T.Mesh(new T.PlaneGeometry(200,200),new T.ShadowMaterial({opacity:.20,color:0x263731}))
  ground.rotation.x=-Math.PI/2
  ground.position.y=-.01
  ground.receiveShadow=true
  world.add(ground)
  const grid=new T.GridHelper(150,75,0xb1b8ad,0xb1b8ad)
  grid.material.transparent=true
  grid.material.opacity=.22
  grid.position.y=-.02
  world.add(grid)
  let current:T.Group|undefined
  let request=0
  const filter=effects?.(renderer,world,cam)
  const render=()=>filter?filter.render():renderer.render(world,cam)
  redraw=()=>{
    if(!request) request=requestAnimationFrame(()=>{request=0;render()})
  }
  controls.addEventListener('change',redraw)
  if(onSelect){
    let origin=[0,0]
    canvas.addEventListener('pointerdown',event=>origin=[event.clientX,event.clientY])
    canvas.addEventListener('pointerup',event=>{
      if(!current||Math.hypot(event.clientX-origin[0],event.clientY-origin[1])>6)return
      const box=canvas.getBoundingClientRect()
      const ray=new T.Raycaster()
      ray.setFromCamera(new T.Vector2((event.clientX-box.x)*2/box.width-1,1-(event.clientY-box.y)*2/box.height),cam)
      const hit=ray.intersectObject(current,true)[0]
      if(hit?.object.userData.n)onSelect(hit.object.userData.n)
    })
  }
  const size=new T.Vector3()
  function resize(){
    const {clientWidth:w,clientHeight:h}=canvas
    if(!w||!h)return
    renderer.setSize(w,h,false)
    filter?.resize(w,h)
    const span=Math.max(Math.hypot(size.x,size.z)*1.12,(size.y+.56*size.z+.2*size.x)*w/h*1.29)
    cam.right=span/2;cam.left=-cam.right
    cam.top=span*h/w/2;cam.bottom=-cam.top
    cam.updateProjectionMatrix()
    redraw()
  }
  new ResizeObserver(resize).observe(canvas)
  function reset(){
    cam.position.copy(controls.target).add(new T.Vector3(36,31,62))
    cam.zoom=1
    controls.update()
    resize()
  }
  function light(west:boolean){
    sun.position.set(west?39:-36,west?19:55,28)
    sun.color.setHex(west?0xffc58b:0xffedd3)
    redraw()
  }
  light(false)
  return {reset,light,render,show(model:T.Group){
    if(current) world.remove(current)
    const box=new T.Box3().setFromObject(model)
    const delta=cam.position.clone().sub(controls.target)
    box.getCenter(controls.target);box.getSize(size)
    sun.target.position.copy(controls.target)
    grid.position.z=controls.target.z
    cam.position.copy(controls.target).add(delta)
    world.add(model)
    if(!current)reset()
    current=model
    controls.update()
    resize()
    render()
  }}
}
