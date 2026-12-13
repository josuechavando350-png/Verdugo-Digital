// A small ZIP32 writer for UTF-8 filenames and stored local artifacts.
const utf8=new TextEncoder()
const crcTable=Array.from({length:256},(_,i)=>{
  for(let j=0;j<8;j++)i=(i&1)?0xedb88320^(i>>>1):i>>>1
  return i>>>0
})
function crc(data){
  let x=-1
  for(const b of data)x=crcTable[(x^b)&255]^(x>>>8)
  return (x^-1)>>>0
}
export function archive(entries){
  let offset=0,size=0,count=0
  const body=[],index=[]
  for(const [name,value] of Object.entries(entries)){
    const label=utf8.encode(name)
    if(!/^[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+$/.test(name)||label.length>120)throw Error('Nombre no admitido')
    const content=typeof value==='string'?utf8.encode(value):value instanceof ArrayBuffer?
      new Uint8Array(value):new Uint8Array(value.buffer,value.byteOffset,value.byteLength)
    const info=new DataView(new ArrayBuffer(26))
    info.setUint16(0,20,true)
    info.setUint16(2,2048,true)
    info.setUint16(8,33,true)
    info.setUint32(10,crc(content),true)
    info.setUint32(14,content.byteLength,true)
    info.setUint32(18,content.byteLength,true)
    info.setUint16(22,label.length,true)
    const record=new DataView(new ArrayBuffer(46))
    record.setUint32(0,0x02014b50,true)
    record.setUint16(4,20,true)
    new Uint8Array(record.buffer,6,26).set(new Uint8Array(info.buffer))
    record.setUint32(42,offset,true)
    index.push(record,label)
    size+=46+label.length
    body.push(new Uint8Array([80,75,3,4]),info,label,content)
    offset+=30+label.length+content.byteLength
    count++
  }
  if(!count||count>65535||size+offset>=0xffffffff)throw Error('Entrega fuera de rango')
  const end=new DataView(new ArrayBuffer(22))
  end.setUint32(0,0x06054b50,true)
  end.setUint16(8,count,true);end.setUint16(10,count,true)
  end.setUint32(12,size,true);end.setUint32(16,offset,true)
  return new Blob([...body,...index,end],{type:'application/zip'})
}
