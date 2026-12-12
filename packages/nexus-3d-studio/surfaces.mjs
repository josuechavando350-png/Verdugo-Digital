import { KHRTextureBasisu } from '@gltf-transform/extensions'
import {loadBasis} from './basis.mjs'
import path from 'node:path'

// Triangles have independent vertices at this point. Split UV seams before welding.
export async function surfaceMaps(doc, materials) {
  const repeat = {stucco:2.5, timber:3.2, rock:4}
  const encode=await loadBasis()
  const buffer = doc.getRoot().listBuffers()[0]
  doc.createExtension(KHRTextureBasisu).setRequired(true)
  for (const mesh of doc.getRoot().listMeshes()) {
    const id=mesh.getName()
    if (!Object.hasOwn(repeat,id)) continue
    const input=path.resolve('assets',materials[id]+'_diff_1k.jpg')
    const texture=doc.createTexture(id).setImage(encode(input)).setMimeType('image/ktx2')
    for (const primitive of mesh.listPrimitives()) {
      const p=primitive.getAttribute('POSITION'), normal=primitive.getAttribute('NORMAL')
      const uv=new Float32Array(2*p.getCount())
      for(let i=0;i<p.getCount();i++){
        const [x,z,negY]=p.getElement(i,[])
        const [a,c,b]=normal.getElement(i,[]).map(Math.abs)
        const horizontal=c>=Math.max(a,b)
        uv[2*i]=(horizontal||a<b?x:-negY)/repeat[id]
        uv[2*i+1]=(horizontal?negY:-z)/repeat[id]
      }
      primitive.setAttribute('TEXCOORD_0',doc.createAccessor().setBuffer(buffer).setType('VEC2').setArray(uv))
      const mat=primitive.getMaterial()
      mat.setBaseColorTexture(texture)
      mat.setBaseColorFactor(({timber:[1,.74,.48,1],rock:[1,.94,.92,1],stucco:[1,.98,.91,1]})[id])
    }
  }
}
