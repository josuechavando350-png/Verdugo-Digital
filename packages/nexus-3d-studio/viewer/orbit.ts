import * as THREE from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'

export async function openModel(canvas: HTMLCanvasElement){
  const model = (await new GLTFLoader().loadAsync('./building.glb')).scene
  const scene=new THREE.Scene()
  scene.background=new THREE.Color(0xebe9e2)
  scene.add(model)
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false})
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5))
  const sun=new THREE.DirectionalLight(0xffebca,2.6)
  sun.position.set(-7,12,9)
  scene.add(sun,new THREE.HemisphereLight(0xfff9ec,0xa9b4bd,1.95))
  const box=new THREE.Box3().setFromObject(model)
  const center=box.getCenter(new THREE.Vector3())
  const radius=box.getSize(new THREE.Vector3()).length()/2
  const camera=new THREE.PerspectiveCamera(38,1,.05,500)
  const controls=new OrbitControls(camera,canvas)
  controls.target.copy(center)
  controls.minDistance=radius*.45
  controls.maxDistance=radius*6
  controls.enablePan=false
  function draw(){
    if(!canvas.hidden) renderer.render(scene,camera)
  }
  function resize(){
    if(!canvas.clientWidth||!canvas.clientHeight) return
    camera.aspect=canvas.clientWidth/canvas.clientHeight
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
    camera.updateProjectionMatrix()
    draw()
  }
  function reset(){
    resize()
    const dist=radius*2.53/Math.min(1,camera.aspect)
    camera.position.copy(center).addScaledVector(new THREE.Vector3(-.47,.28,1).normalize(),dist)
    controls.update()
    draw()
  }
  controls.addEventListener('change',draw)
  window.addEventListener('resize', resize)
  reset()
  canvas.dataset.ready='true'
  return reset
}
