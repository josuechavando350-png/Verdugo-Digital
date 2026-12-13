import {LASExporter} from '../assets/plus-tools/potree.mjs'
import {Box3,Vector3} from 'three'
import fs from 'node:fs'

const {position,rgba}=JSON.parse(fs.readFileSync(0,'utf8'))
const numPoints=position.length/3
const boundingBox=new Box3().setFromArray(position)
if(!Number.isInteger(numPoints)||!numPoints||rgba.length!==numPoints*4||
   boundingBox.getSize(new Vector3()).length()>100000)throw Error('Nube no válida')
const single=Array(numPoints).fill(1)
const data={position,rgba,returnNumber:single,numberOfReturns:single}
const result=Buffer.from(LASExporter.toLAS({numPoints,data,boundingBox}))
// Potree leaves legacy return counts blank. These are single synthetic returns.
result.writeUInt32LE(numPoints,111)
fs.writeFileSync(process.argv[2],result)
