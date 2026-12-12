// Pinned official Basis Universal WASM. Never ship the encoder or a native KTX library.
import fs from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {createRequire} from 'node:module'
import {execFileSync} from 'node:child_process'
const require=createRequire(import.meta.url)

export async function loadBasis(){
  const pins=JSON.parse(await fs.readFile('encoder.json','utf8'))
  for(const file of pins){
    const bytes=await fs.readFile('assets/'+file.name)
    if(createHash('sha256').update(bytes).digest('hex')!==file.sha256) throw Error('Codificador modificado')
  }
  const mod=await require('./assets/basis_encoder.cjs')()
  mod.initializeBasis()
  return input=>{
    const pixels=execFileSync('ffmpeg',['-nostdin','-v','error','-threads','1','-i',input,
      '-frames:v','1','-pix_fmt','rgba','-f','rawvideo','pipe:1'],{maxBuffer:5*1024*1024,timeout:30000})
    if(pixels.length!==1024*1024*4) throw Error('Se esperaba un mapa RGBA de 1024 × 1024')
    const encoder=new mod.BasisEncoder()
    try{
      encoder.setCreateKTX2File(true)
      encoder.setKTX2AndBasisSRGBTransferFunc(true)
      encoder.setUASTC(false)
      encoder.setMipGen(true)
      encoder.setMipSRGB(true)
      encoder.setPerceptual(true)
      encoder.setQualityLevel(153)
      encoder.setSliceSourceImage(0,new Uint8Array(pixels),1024,1024,false)
      const dest=new Uint8Array(pixels.length)
      const length=encoder.encode(dest)
      if(length<=0) throw Error('Falló la conversión ETC1S')
      const image=dest.slice(0,length)
      const test=new mod.KTX2File(image)
      try{
        if(!test.isValid() || !test.isETC1S() || test.getLevels()!==11 || test.getWidth()!==1024 ||
           test.getHeight()!==1024 || !test.startTranscoding()) throw Error('KTX2 inválido')
      }finally{test.close();test.delete()}
      return image
    }finally{encoder.delete()}
  }
}
