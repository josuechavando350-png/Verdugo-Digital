import {readFileSync} from 'node:fs'
import {design} from './layout.mjs'
process.stdout.write(JSON.stringify(design(JSON.parse(readFileSync(0,'utf8')))))
