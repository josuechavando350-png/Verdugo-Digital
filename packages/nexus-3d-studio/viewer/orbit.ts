import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js'
import { getGPUTier } from 'detect-gpu'

const local = import.meta.glob('../node_modules/detect-gpu/dist/benchmarks/*.json',
  {eager:true,import:'default'}) as Record<string,any[]>

export async function openModel(canvas: HTMLCanvasElement){
  const renderer = new THREE.WebGLRenderer({canvas,antialias:true,alpha:false})
  const {tier} = await getGPUTier({glContext:renderer.getContext(),override:{
    loadBenchmarks: async file => local['../node_modules/detect-gpu/dist/benchmarks/'+file] ?? []
  }})
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,[1,1.2,1.5,2][tier] || 1))
  const decoder=new KTX2Loader().setWorkerLimit(2).detectSupport(renderer)
  const loader=new GLTFLoader().setKTX2Loader(decoder)
  const gltf=await loader.loadAsync('./building.glb').finally(()=>decoder.dispose())
  const model=gltf.scene
  const scene=new THREE.Scene()
  scene.background=new THREE.Color(0xe3e9e7)
  scene.add(model)
  const sun=new THREE.DirectionalLight(0xffe1b8,3.3)
  sun.position.set(-9,5,4)
  scene.add(sun,new THREE.HemisphereLight(0xf9f8f3,0xb3b3be,1.55))
  const box=new THREE.Box3().setFromObject(model)
  const center=box.getCenter(new THREE.Vector3())
  const radius=box.getSize(new THREE.Vector3()).length()/2
  const camera=new THREE.PerspectiveCamera(38,1,.05,500)
  const controls=new OrbitControls(camera,canvas)
  controls.target.copy(center)
  controls.minDistance=radius*.45
  controls.maxDistance=radius*6
  controls.enablePan=false
  const clip=gltf.animations[0]
  const dolly=gltf.cameras[0] as THREE.PerspectiveCamera
  if(!clip || !dolly) throw Error('No hay cámara de recorrido')
  const mixer=new THREE.AnimationMixer(model)
  const action=mixer.clipAction(clip)
  action.setLoop(THREE.LoopOnce,1)
  action.clampWhenFinished=true
  action.play()
  const hfov=Math.tan(THREE.MathUtils.degToRad(dolly.fov)/2)*dolly.aspect
  let orbit=true
  function draw(){
    if(!canvas.hidden) renderer.render(scene,orbit?camera:dolly)
  }
  function resize(){
    if(!canvas.clientWidth||!canvas.clientHeight) return
    camera.aspect=dolly.aspect=canvas.clientWidth/canvas.clientHeight
    dolly.fov=THREE.MathUtils.radToDeg(2*Math.atan(hfov/dolly.aspect))
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
    camera.updateProjectionMatrix()
    dolly.updateProjectionMatrix()
    draw()
  }
  function reset(){
    orbit=true
    resize()
    const dist=radius*2.53/Math.min(1,camera.aspect)
    camera.position.copy(center).addScaledVector(new THREE.Vector3(-.47,.28,1).normalize(),dist)
    controls.update()
    draw()
  }
  function seek(fraction:number) {
    orbit=false
    action.paused=false
    mixer.setTime(clip.duration*Math.min(.999999,Math.max(0,fraction)))
    draw()
  }
  controls.addEventListener('start',()=>{
    if(!orbit){
      camera.position.copy(dolly.position)
      orbit=true
    }
  })
  controls.addEventListener('change',draw)
  const slider=document.getElementById('tour') as HTMLInputElement
  slider.oninput=()=>seek(slider.valueAsNumber/100)
  window.addEventListener('resize',resize)
  reset()
  canvas.dataset.ready='true'
  canvas.dataset.tier=String(tier)
  canvas.dataset.textures=String(model.children.filter((o:any)=>o.material?.map?.isCompressedTexture||o.material?.map).length)
  canvas.dataset.camera=String(clip.tracks.length)
  return reset
}
