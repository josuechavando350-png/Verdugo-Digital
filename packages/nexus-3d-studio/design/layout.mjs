// Shared, dependency-free metric solid definitions for both CAD and WebGL.
// Rings have no repeated closing vertex. X east, Y north and Z up.
export const footprints={
  'Barra':[[0,0],[1,0],[1,1],[0,1]],
  'En L':[[0,0],[.52,0],[.52,.45],[1,.45],[1,1],[0,1]],
  'En U':[[0,0],[.29,0],[.29,.4],[.71,.4],[.71,0],[1,0],[1,1],[0,1]],
  'Escalón':[[0,0],[.4,0],[.4,.18],[.72,.18],[.72,.36],[1,.36],[1,1],[0,1]]
}
export const area=ring=>ring.reduce((a,[x,y],i)=>{
  const [u,v]=ring[(i+1)%ring.length]
  return a+x*v-y*u
},0)/2
const fail=message=>{throw Error(message)}
function edges(ring){
  return ring.map(([x,y],i)=>{
    const [a,b]=ring[(i+1)%ring.length], length=Math.hypot(a-x,b-y)
    if((x!==a && y!==b)||length<.49) fail('Se necesitan tramos ortogonales de 49 cm o más.')
    return {x,y,a,b,length,dx:Math.sign(a-x),dy:Math.sign(b-y)}
  })
}
function simple(sides){
  const overlap=(a,b,c,d)=>Math.max(Math.min(a,b),Math.min(c,d))<=Math.min(Math.max(a,b),Math.max(c,d))+.00001
  for(const [i,s] of sides.entries()){
    const prev=sides.at(i-1)
    if(s.dx*prev.dx+s.dy*prev.dy!==0) fail('Elimina los vértices alineados o repetidos.')
    for(let j=0;j<i-1;j++){
      const t=sides[j]
      if(i===sides.length-1&&j===0)continue
      if(overlap(s.x,s.a,t.x,t.a)&&overlap(s.y,s.b,t.y,t.b))fail('El contorno se cruza o se toca.')
    }
  }
}
function inset(sides,dist){
  return sides.map((s,i)=>{
    const t=sides.at(i-1)
    return [s.x-s.dy*dist(s)-t.dy*dist(t),s.y+s.dx*dist(s)+t.dx*dist(t)]
  })
}
export function design(b){
  const {width:w,depth:d,levels:n,storey:h,terrace:t,outline}=b
  for(const [v,min,max] of [[w,16,30],[d,8,16],[n,1,6],[h,2.8,4.2],[t,1.8,3.6]])
    if(!Number.isFinite(v)||v<min||v>max)fail('Medida fuera del rango del estudio.')
  if(!Number.isInteger(n)||!Array.isArray(outline)||outline.length<4||outline.length>24||
    outline.some(p=>!Array.isArray(p)||p.length!==2||!p.every(x=>Number.isFinite(x)&&x>=0&&x<=1)))
    fail('Planta o número de niveles inválido.')
  for(const axis of [0,1]){
    const values=outline.map(p=>p[axis])
    if(Math.min(...values)!==0||Math.max(...values)!==1)fail('La planta no abarca las cotas indicadas.')
  }
  const ring=outline.map(([x,y])=>[(x-.5)*w,y*d]), sides=edges(ring)
  simple(sides)
  if(area(ring)<=0)fail('El perímetro debe ser antihorario.')
  const inner=edges(inset(sides,s=>s.dx===1?t:.72))
  simple(inner)
  const railing=edges(inset(sides,()=>.135))
  if([inner,railing].some(list=>list.some((s,i)=>s.dx!==sides[i].dx||s.dy!==sides[i].dy||s.length<.64)))
    fail('La terraza no cabe. Aumenta el fondo o reduce su ancho.')
  const solids=[]
  const add=(material,ring,z0,z1)=>solids.push({material,ring,z0,z1})
  function strip({x,y,dx,dy},material,a,b,left,right,z0,z1){
    const point=(u,v)=>[x+dx*u-dy*v,y+dy*u+dx*v]
    add(material,[point(a,left),point(b,left),point(b,right),point(a,right)],z0,z1)
  }
  for(let floor=0;floor<=n;floor++){
    const base=floor*h,z=base+.42,top=base+h
    add('stucco',ring,base,z)
    if(floor===n)break
    add('timber',inset(sides,()=>.18),top-.075,top)
    for(const [i,s] of inner.entries()){
      const l=s.length, r=railing[i]
      // piers, glazing, vertical bronze mullions and movable screens
      strip(s,'rock',-.12,.12,-.12,.12,z,top-.075)
      strip(s,s.dx===-1?'rock':'glass',.12,l-.12,-.035,.035,z,top-.075)
      const panels=Math.max(1,Math.ceil(l/1.72))
      for(let j=1;j<panels;j++){
        const u=l*j/panels
        strip(s,'bronze',u-.029,u+.029,-.085,-.035,z,top-.075)
      }
      if(s.dx===1 || (s.dy && l>3)){
        const count=Math.min(19,Math.floor(l/3/.17))
        const start=(floor+i)%2?.19:l-.19-count*.17
        for(let j=0;j<count;j++){
          const u=start+j*.17
          strip(s,'timber',u,u+.084,-.32,-.11,z,top-.075)
        }
      }
      if(floor){
        strip(r,'rail',.012,r.length-.012,-.011,.011,z,z+1.01)
        strip(r,'bronze',.021,r.length-.021,-.021,.021,z+1.01,z+1.05)
      }
    }
  }
  return {ring,solids,area:area(ring),height:n*h+.42}
}
