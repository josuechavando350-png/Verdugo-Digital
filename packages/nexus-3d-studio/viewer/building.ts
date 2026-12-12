import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js'
import { getGPUTier } from 'detect-gpu'

const local = import.meta.glob('../node_modules/detect-gpu/dist/benchmarks/*.json',
  {eager:true,import:'default'}) as Record<string,any[]>

export async function loadBuilding(renderer: THREE.WebGLRenderer, source: string|ArrayBuffer) {
  const {tier} = await getGPUTier({glContext:renderer.getContext(),override:{
    loadBenchmarks: async file => local['../node_modules/detect-gpu/dist/benchmarks/'+file] ?? []
  }})
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,[1,1.2,1.5,2][tier] || 1))
  const decoder=new KTX2Loader().setWorkerLimit(2).detectSupport(renderer)
  const loader=new GLTFLoader().setKTX2Loader(decoder)
  return (typeof source==='string'?loader.loadAsync(source):loader.parseAsync(source,''))
    .finally(()=>decoder.dispose()).then(gltf=>({gltf,tier}))
}
