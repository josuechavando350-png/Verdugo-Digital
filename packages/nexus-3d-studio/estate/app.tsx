import {h,render,Fragment} from 'preact'
import {useState,useEffect,useRef} from 'preact/hooks'
import extra from './extras'
import {Group} from 'three'
import {assemble,stage} from '../design/geometry'

type State='disponible'|'apartado'|'vendido'
type Unit={n:number,x:number[],y:number[],terraza_desde:number,estatus:State,precio:number|null}
const {project:p,solids,audit,cover,pins,depth,depthImage}=(window as any).INITIAL
const options:State[]=['disponible','apartado','vendido']
const number=(n:number)=>String(n).padStart(2,'0')
const money=(price:number|null)=>price?'$'+price.toLocaleString('es-MX')+' MXN':'Precio por confirmar'
const dataKey='n3d.local.v1.'+depth.inputs.image
const localKey=dataKey+((window as any).INITIAL.edition??'')
const statuses=(rows:Unit[])=>rows.map(({n,estatus,precio})=>({n,estatus,precio:precio??null}))
function read(input:string):Unit[]{
  const model=JSON.parse(input)
  if(model.id!==dataKey||!Array.isArray(model.items)||model.items.length!==p.condos.length)throw Error('Respaldo de otra maqueta')
  return p.condos.map((row:Unit,i:number)=>{
    const {n,estatus,precio}=model.items[i]
    if(n!==row.n||!options.includes(estatus)||!(precio===null||(Number.isSafeInteger(precio)&&precio>=1&&precio<=99999999999)))
      throw Error('Inventario incorrecto')
    return {...row,estatus,precio}
  })
}
function restore(){
  try{const raw=localStorage.getItem(localKey);return raw?read(raw):p.condos}catch{return p.condos}
}
function saveFile(text:string,name:string,type='application/json'){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([text],{type:type+';charset=utf-8'}))
  a.download=name;document.body.append(a);a.click();a.remove()
  setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}

function portableEdition(rows){
  if((window as any).VD?.save)return (window as any).VD.save()
  // Keep only the compiled program and the revised data, never the live editing DOM.
  const script=document.getElementById('studio-code')!
  const credit=script.nextSibling
  if(credit?.nodeType!==Node.COMMENT_NODE)throw Error('Faltan avisos de licencia')
  const edition='.'+Array.from(crypto.getRandomValues(new Uint32Array(3))).join('-')
  const payload={...(window as any).INITIAL,edition,project:{...p,condos:rows}}
  const data=document.createElement('script')
  const json=value=>JSON.stringify(value).replaceAll('<','\\u003c')
  data.textContent='window.SCANS='+json((window as any).SCANS)+';window.INITIAL='+json(payload)
  const output='<!doctype html><html lang="es-MX"><head><meta charset="utf-8">'+
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'+
    '<title>Estudio del conjunto</title>'+document.querySelector('head style')!.outerHTML+
    '</head><body><div id="root"></div>'+data.outerHTML+script.outerHTML+
    '<!--'+credit.textContent+'--></body></html>'
  saveFile(output,'estudio-actualizado.html','text/html')
}

function MapView({rows,selected,select}){
  const w=p.terreno.frente,d=Math.max(...p.terreno.poligono.map(pt=>pt[1]))
  const rect=r=>({x:r.x[0],y:d-r.y[1],width:r.x[1]-r.x[0],height:r.y[1]-r.y[0]})
  return <svg class="plan" role="group" aria-label="Plano de conjunto" viewBox={[-1,-1,w+2,d+4].join(' ')} style={{background:'#dbded2'}}>
    <polygon fill="#fffdf6" stroke="#224d44" stroke-width=".12" points={p.terreno.poligono.map(([x,y])=>x+','+(d-y)).join(' ')}/>
    {p.alberca.map(r=><rect {...rect(r)} fill="#4ca9b5"/>)}
    {[p.lobby,p.amenidades].map((r,i)=><g><rect {...rect(r)} fill="#c6b495"/>
      <text font-size=".93" text-anchor="middle" transform={'translate('+((r.x[0]+r.x[1])/2)+' '+(d-(r.y[0]+r.y[1])/2)+') rotate(-90)'}>{i?'Club':'Lobby'}</text></g>)}
    {rows.map((r:Unit)=><g class={r.estatus} data-map={r.n} style={{cursor:'pointer'}} onClick={()=>select(r.n)}>
      <rect {...rect(r)} height={r.y[1]-r.terraza_desde} fill="var(--tone)" stroke={selected===r.n?'#faaf53':'#fffdf6'} stroke-width={selected===r.n?.32:.09}/>
      <rect x={r.x[0]+.1} y={d-r.y[0]} width={r.x[1]-r.x[0]-.2} height={r.y[0]-r.terraza_desde-.1} fill="#faf4d6" opacity=".6"/>
      <text x={(r.x[0]+r.x[1])/2} y={d-(r.y[0]+r.y[1])/2+.55} fill="#fff" font-size="1.38" text-anchor="middle">{number(r.n)}</text>
    </g>)}
    <rect x="-1" y={d+.3} width={w+2} height="3" fill="#406f73"/>
    <text x={w/2} y={d+2.05} text-anchor="middle" font-size="1.13" fill="#fff">MAR   ·   FRENTE DE {w} m</text>
  </svg>
}

function Study(){
  const [rows,setRows]=useState<Unit[]>(restore)
  const studio=(window as any).VD
  const [n,select]=useState(rows.find(r=>r.n===studio?.selection)?.n??rows[0].n)
  const [mode,change]=useState('Vista')
  const [edit,panel]=useState(false),[notice,say]=useState('')

  const [staged,prepare]=useState<Unit[]|null>(null)
  const [failed,fail]=useState(false)
  const active=rows.find(r=>r.n===n)!
  const [draft,set]=useState({status:active.estatus,price:String(active.precio??'')})
  if(studio){studio.rows=rows;studio.selection=n;studio.mode=mode}
  const canvas=useRef<HTMLCanvasElement>(null)
  const world=useRef<any>(null)
  const root=useRef<Group>()
  const unit=rows.find(r=>r.n===n)!
  const rec=audit.por_modulo_y_planta.find(v=>v.n===n)
  const portable=list=>JSON.stringify({id:dataKey,items:statuses(list)},null,2)
  const id='Condo '+number(n)
  const name=p.proyecto.split(' ')
  const width=(unit.x[1]-unit.x[0]).toFixed(2)
  const length=(unit.y[1]-unit.y[0]).toFixed(2)
  function pick(value){
    const next=rows.find(r=>r.n===value)
    if(!next)return
    select(value);set({status:next.estatus,price:String(next.precio??'')});say('');prepare(null)
  }
  function persist(next){
    setRows(next)
    const row=next.find(r=>r.n===n)
    set({status:row.estatus,price:String(row.precio??'')})
    try{localStorage.setItem(localKey,portable(next));say('Guardado en este navegador. Descarga una copia antes de cambiar de archivo.')}
    catch{say('Actualizado solo en esta sesión. Descarga el respaldo para conservar los cambios.')}
    prepare(null)
  }
  function commit(e){
    e.preventDefault()
    const str=draft.price.trim()
    if(str&&!/^[1-9]\d{0,10}$/.test(str))return say('Usa pesos enteros positivos, sin símbolos ni separadores.')
    const next=rows.map(r=>r.n===n?{...r,estatus:draft.status,precio:str?Number(str):null}:r)
    persist(next)
  }
  const activePick=useRef(pick)
  activePick.current=pick
  useEffect(()=>{
    document.title=p.proyecto+' · Estudio preliminar'
    if(mode!=='3D'||failed)return
    if(!world.current){
      try{
        const view=stage(canvas.current!,v=>activePick.current(v),extra?.effects)
        const group=new Group()
        group.add(assemble([{material:'site',ring:p.terreno.poligono,z0:-.35,z1:0}]))
        for(const r of p.alberca){
          const [a,b]=r.x,[c,d]=r.y
          group.add(assemble([{material:'pool',ring:[[a,c],[b,c],[b,d],[a,d]],z0:0,z1:.04}]))
        }
        for(const k of [0,...rows.map(r=>r.n)]){
          const block=assemble(solids.filter(s=>s.n===k))
          for(const mesh of block.children as any[]){
            mesh.material=mesh.material.clone()
            mesh.userData.n=k
          }
          group.add(block)
        }
        if(extra)group.add(extra.furniture(view.render))
        view.show(group)
        world.current=view;root.current=group
      }catch{fail(true);change('Planta');say('WebGL no disponible. Usa la vista en planta.');return}
    }
    if(studio?.gardenModel && root.current!.userData.gardenVersion!==studio.version){
      const view=root.current!
      const old=view.getObjectByName('JardinEstudio')
      if(old)view.remove(old)
      const copy=studio.gardenModel.clone()
      copy.name='JardinEstudio'
      view.add(copy)
      view.userData.gardenVersion=studio.version
    }
    root.current!.traverse((obj:any)=>{
      if(obj.isMesh&&obj.userData.n)obj.material.emissive.setHex(obj.userData.n===n?0x773208:0)
    })
    world.current.render()
  },[mode,n])
  const counts=options.map(status=>rows.filter(u=>u.estatus===status).length)
  const levels=p.niveles+' niveles · '+p.altura_nivel.toFixed(2)+' m por nivel'
  return <>
    <header><div class="brand">
      <svg class="mark" viewBox="0 0 48 48" fill="none" stroke="#986635" stroke-width="1.4">
        <circle cx="24" cy="24" r="21"/>{[0,1,2,3,4].map(i=><path d={'M'+(9+i*2)+' 31 Q'+(19+i*4)+' '+(10+i*3)+' 39 '+(21+i*3)}/>)}
      </svg>
      <div><h1>{name[0]}</h1><small>{name.slice(1).join(' ')} · {p.zona}</small></div>
    </div><button id="panel" aria-pressed={edit} onClick={()=>{panel(!edit);pick(n);if(!edit)requestAnimationFrame(()=>document.getElementById('editor')?.scrollIntoView({block:'center'}))}}>{edit?'Cerrar panel':'Panel local'}</button></header>
    <main>
      <section>
        <nav>{['Vista','3D','Planta','IA',...(extra?['Recorrido','Detalle','Mapa',...(extra.field?['Terreno']:[])]:[])].map(m=><button data-mode={m} disabled={m==='3D'&&failed} aria-pressed={mode===m} onClick={()=>change(m)}>{m==='IA'&&!extra?'Profundidad IA':m}</button>)}</nav>
        <div id="media">
          <figure hidden={mode!=='Vista'}>
            <img src={cover} alt="Estudio arquitectónico frente al mar"/>
            {rows.map((r,i)=>{
              const [x,y]=pins[r.n],off=i%2===0?4:15
              return <button class={'pin '+r.estatus} style={{left:x*100+'%',top:(y*100-off)+'%','--tail':off*.5625+'cqw'}}
                 aria-label={'Ver condo '+r.n+', '+r.estatus} aria-pressed={r.n===n} onClick={()=>pick(r.n)}>{r.n}</button>
            })}
          </figure>
          <figure hidden={mode!=='3D'}><canvas ref={canvas} aria-label="Modelo tridimensional del conjunto"/>
            {extra&&<div id="tuning"/>}<button id="center" onClick={()=>world.current?.reset()}>Centrar</button></figure>
          <figure hidden={mode!=='Planta'}><MapView rows={rows} selected={n} select={pick}/></figure>
          {extra?.plus?mode==='IA'&&<extra.Cutout depthImage={depthImage} depth={depth}/>:<figure hidden={mode!=='IA'}><img class="depth" src={depthImage} alt="Mapa de profundidad relativa del render"/></figure>}
          {extra&&mode==='Detalle'&&<extra.Detail n={n}/>}
          {extra&&mode==='Mapa'&&<extra.Plot n={n} pick={pick} rows={rows}/>}
          {extra&&(mode==='Recorrido'||mode==='Terreno')&&<extra.Journey key={mode} n={n} rows={rows} pick={pick} showField={mode==='Terreno'} price={money(unit.precio)}/>}
          <div id="hint"><span>{({'Vista':'Toca un número para ver la ficha','3D':'Gira, acerca o toca un módulo','Planta':'Planta aproximada · Toca un módulo','IA':extra?.plus?'Profundidad y recorte de la maqueta':'Tonos claros indican cercanía','Detalle':'Amplía con dos dedos · Máscara experimental','Mapa':'Plano local sin georreferencia','Terreno':extra?.field?.synthetic?'Simulación · Gira con un dedo':'Captura sin validar','Recorrido':'Desliza la barra o usa las flechas'})[mode]}</span><span>Prueba local</span></div>
        </div>
        {mode==='Terreno'&&<extra.FieldNote n={n}/>}
        {mode==='IA'&&!extra?.plus&&<div class="alert">Depth Anything V2 Small en CPU. Comparación de {depth.result.rays} puntos del render con la cámara 3D. Correlación de Spearman {depth.result.spearman.toFixed(3)}. Sin escala métrica ni validación en campo.</div>}
        <div id="info"><details><summary>Datos y observaciones del conjunto</summary>
          <p>{p.terreno.frente} m de frente · {audit.terreno_m2.toFixed(2)} m² de terreno · {levels} · {audit.altura_m.toFixed(2)} m de altura nominal.</p>
          <p>Las {rows.length} fichas representan módulos en planta. Falta confirmar si cada nivel se comercializa por separado. La vegetación, las fachadas y los acabados son propuestas.</p>
          {audit.advertencias.map(w=><p class="alert">{w.elementos?w.elementos.join(' y ')+' se superponen '+w.traslape_m2+' m².':w.elemento+' excede el lindero en '+w.fuera_m2+' m².'} Revisar en el plano original.</p>)}
          <p>Para sustituir el modelo de prueba se necesitan plano autorizado, identificadores por nivel, inventario, precios y video continuo con escala. La actualización local no sincroniza otros dispositivos.</p>
        </details></div>
      </section>
      <aside>
        <div class="row"><small>Inventario de prueba</small><small>{rows.length} módulos</small></div>
        <div class="legend">{['Disponibles','Apartados','Vendidos'].map((v,i)=><span class={options[i]}><i class="dot"/>{counts[i]} {v.toLowerCase()}</span>)}</div>
        <div class="tabs">{rows.map(r=><button data-unit={r.n} class={r.estatus} aria-pressed={r.n===n} aria-label={'Condo '+number(r.n)+' '+r.estatus} onClick={()=>pick(r.n)}>{number(r.n)}</button>)}</div>
        <div class="unit">
          <div class="row"><h2>{id}</h2><span id="status" class={'pill '+unit.estatus}><i class="dot"/>{unit.estatus}</span></div>
          <span class="price">{money(unit.precio)}</span>
          <div class="summary">{[['Interior',rec.interior_m2],['Terraza',rec.terraza_m2],['Huella',rec.huella_m2]].map(([key,m])=><div><small>{key}</small><strong>{m.toFixed(2)} m²</strong></div>)}</div>
          <p class="muted">{width} × {length} m interiores. Terraza de {(unit.y[0]-unit.terraza_desde).toFixed(2)} m de fondo hacia el mar. Áreas brutas aproximadas por planta, antes de descontar muros.</p>
          {!edit&&<div class="controls">
            <button id="print" onClick={()=>{change('Vista');requestAnimationFrame(()=>window.print())}}>Ficha PDF</button>
            {p.whatsapp_ventas&&<a id="contact" class="cta" rel="noreferrer noopener" target="_blank" href={'https://wa.me/'+p.whatsapp_ventas.slice(1)+'?text='+encodeURIComponent('Me interesa el '+id+' de '+p.proyecto+'. ¿Podrían confirmar su información?')}>WhatsApp</a>}
          </div>}
        </div>
        {extra&&!edit&&<extra.tools n={n} pick={pick}/>}
        {edit&&<form id="editor" onSubmit={commit}>
          <small>Editar {id}</small>
          <label>Estatus<select id="state" value={draft.status} onChange={e=>set({...draft,status:e.currentTarget.value as State})}>
            {options.map(v=><option value={v}>{v[0].toUpperCase()+v.slice(1)}</option>)}</select></label>
          <label>Precio en pesos mexicanos<input id="price" inputMode="numeric" maxLength={12} placeholder="Sin definir" value={draft.price} onInput={e=>set({...draft,price:e.currentTarget.value})}/></label>
          <button class="cta" id="commit">Guardar cambios</button>
          <button type="button" onClick={()=>pick(n)}>Descartar edición</button>
        </form>}
        {notice&&<p class="muted" role="status">{notice}</p>}
        {edit&&<details id="backup"><summary>Respaldar o restaurar inventario</summary>
          <p>Solo incluye las unidades, los estatus y los precios de esta versión.</p>
          {extra&&<><p>La copia HTML incluye el visor, los datos del proyecto, los precios y el contacto de ventas. Guárdala de forma privada. Los PDF ya descargados conservan sus datos anteriores.</p>
            <button id="edition" class="cta" onClick={()=>portableEdition(rows)}>{studio?'Guardar estudio completo':'Guardar visor actualizado'}</button></>}
          <button id="export" onClick={()=>saveFile(portable(rows),'inventario.json')}>Descargar copia</button>
          {extra&&<button id="source-save" onClick={()=>saveFile(JSON.stringify({...p,condos:rows},null,2),'proyecto.json')}>Guardar proyecto completo</button>}
          <button id="import" onClick={()=>document.getElementById('upload')!.click()}>Leer copia</button>
          <input id="upload" hidden type="file" accept=".json" onChange={async e=>{
            const file=e.currentTarget.files?.[0];e.currentTarget.value='';prepare(null)
            if(!file)return
            try{if(file.size>16000)throw Error()
              prepare(read(await file.text()));say('Copia válida. Revisa los cambios antes de reemplazar el inventario.')
            }catch{say('Respaldo no válido o de otra maqueta. Los datos actuales se conservaron.')}
          }}/>
          {staged&&<div>{staged.map(r=><p>{number(r.n)} · {r.estatus} · {money(r.precio)}</p>)}
            <button id="restore" onClick={()=>persist(staged)}>Confirmar restauración</button>
            <button onClick={()=>prepare(null)}>Cancelar</button></div>}
        </details>}
      </aside>
    </main>
    <footer><span>{p.ubicacion}</span><span>Visualización conceptual · Sin validez constructiva ni comercial</span></footer>
  </>
}
render(<Study/>,document.getElementById('root')!)
