import {Journey,FieldNote} from './journey'
import {getGPUTier} from 'detect-gpu'
import {Text,configureTextBuilder} from 'troika-three-text'
import {h,Fragment} from 'preact'
import {useEffect,useState,useRef} from 'preact/hooks'
import {EffectComposer,EffectPass,RenderPass,BrightnessContrastEffect} from 'postprocessing'
import GUI from 'lil-gui'
import OpenSeadragon from 'openseadragon'
import * as maplibregl from 'maplibre-gl'
import {Howl} from 'howler'
import {Group} from 'three'
import {assemble} from '../design/geometry'

const {project:p,cover,extension:lab}=(window as any).INITIAL
maplibregl.setWorkerCount(1)
maplibregl.setWorkerUrl(URL.createObjectURL(new Blob([lab.worker],{type:'text/javascript'})))
const find=n=>lab.units.find(u=>u.n===n)
let audio:any
function tone(n){
  if(!audio)audio=new Howl({src:[lab.sound],format:['wav'],volume:.24})
  const id=audio.play()
  const ratio=(p.condos.find(u=>u.n===n).x[0]/p.terreno.frente)*2-1
  audio.stereo(ratio,id)
  audio.rate(1+ratio*.2,id)
}
function effects(renderer,scene,cam){
  const local=import.meta.glob('../node_modules/detect-gpu/dist/benchmarks/*.json',{eager:true,import:'default'})
  getGPUTier({glContext:renderer.getContext(),override:{
    loadBenchmarks:async file=>local['../node_modules/detect-gpu/dist/benchmarks/'+file]??[]
  }}).then(({tier})=>{
    document.getElementById('tuning').dataset.tier=String(tier)
    renderer.setPixelRatio(Math.min(devicePixelRatio,[1,1.2,1.5,2][tier]||1))
    const c=renderer.domElement
    if(c.clientWidth&&c.clientHeight){
      composer.setSize(c.clientWidth,c.clientHeight)
      composer.render()
    }
  })
  const composer=new EffectComposer(renderer,{multisampling:0})
  const effect=new BrightnessContrastEffect({brightness:0,contrast:.05})
  composer.addPass(new RenderPass(scene,cam))
  composer.addPass(new EffectPass(cam,effect))
  const gui=new GUI({container:document.getElementById('tuning')!,title:'Iluminación',width:162})
  gui.add(effect,'brightness',-.2,.2,.01).name('Brillo').onChange(()=>composer.render())
  gui.add(effect,'contrast',-.3,.3,.01).name('Contraste').onChange(()=>composer.render())
  gui.close()
  return {render:()=>composer.render(),resize:(w,h)=>composer.setSize(w,h)}
}
configureTextBuilder({useWorker:false})
function wrapLabel(label){
  const draw=label.onBeforeRender.bind(label)
  return function(renderer,scene,camera,...args){
    label.quaternion.copy(camera.quaternion)
    draw(renderer,scene,camera,...args)
  }
}
function furniture(redraw){
  const group=new Group()
  for(const u of lab.units){
    const mesh=assemble(u.seats.map(([x,y])=>({material:'timber',z0:.16,z1:.61,
      ring:[[x-.25,y-.25],[x+.25,y-.25],[x+.25,y+.25],[x-.25,y+.25]]})))
    for(const child of mesh.children as any[]){
      child.material=child.material.clone()
      child.userData.n=u.n
    }
    group.add(mesh)
    const unit=p.condos.find(v=>v.n===u.n)
    const label=new Text()
    label.gpuAccelerateSDF=false
    label.font=lab.font;label.text=String(u.n).padStart(2,"0");label.fontSize=1.68
    label.color=0xfff7dd;label.outlineColor=0x142d2d;label.outlineWidth=.09
    label.anchorX="center";label.anchorY="middle"
    label.position.set((unit.x[0]+unit.x[1])/2,p.niveles*p.altura_nivel+1.45,-unit.terraza_desde)
    label.onBeforeRender=wrapLabel(label)
    label.raycast=()=>{}
    group.add(label)
    label.sync(()=>{document.getElementById("tuning").dataset.digits="ready";redraw()})
  }
  return group
}
function Detail({n}){
  const root=useRef(null)
  const zoom=useRef(null)
  const [show,set]=useState(true)
  useEffect(()=>{
    const viewer=OpenSeadragon({element:root.current,showNavigationControl:false,
      maxZoomPixelRatio:4,animationTime:.25,visibilityRatio:.7,gestureSettingsMouse:{clickToZoom:true},
      tileSources:{type:'image',url:cover,buildPyramid:false}})
    zoom.current=viewer
    viewer.addHandler('open',()=>{
      if(show){
        const mask=document.createElement('img')
        mask.src=lab.outlines[n]
        mask.alt='Segmento del modelo'
        mask.className='mask'
        viewer.addOverlay({element:mask,location:new OpenSeadragon.Rect(0,0,1,9/16)})
      }
      if(root.current)root.current.dataset.ready='yes'
    })
    return ()=>viewer.destroy()
  },[n,show])
  return <figure class="lab"><div class="zoom" ref={root}/>
    <div class="zoomcontrols">
      <button onClick={()=>zoom.current.viewport.goHome()}>Centrar</button>
      <button id="overlay" onClick={()=>set(!show)} aria-pressed={show}>Silueta {n}</button>
    </div></figure>
}
function Plot({n,pick,rows}){
  const root=useRef(null)
  const [fail,error]=useState(false)
  useEffect(()=>{
    let map:any
    const origin=maplibregl.MercatorCoordinate.fromLngLat({lng:0,lat:0})
    const scale=origin.meterInMercatorCoordinateUnits()
    function xy([x,y]){
      return new maplibregl.MercatorCoordinate(origin.x+x*scale,origin.y-y*scale,0).toLngLat().toArray()
    }
    const poly=(ring,num,color)=>({type:'Feature',properties:{num,color},
      geometry:{type:'Polygon',coordinates:[[...ring,ring[0]].map(xy)]}})
    const corners=r=>[[r.x[0],r.terraza_desde??r.y[0]],[r.x[1],r.terraza_desde??r.y[0]],[r.x[1],r.y[1]],[r.x[0],r.y[1]]]
    const pieces=[poly(p.terreno.poligono,0,'#e8dfca'),...rows.map(u=>poly(corners(u),u.n,n===u.n?'#e48243':
      ({disponible:'#467876',apartado:'#ae7737',vendido:'#7f5254'})[u.estatus])),
      ...p.alberca.map(r=>poly(corners(r),0,'#41acae')), ...[p.amenidades,p.lobby].map(r=>poly(corners(r),0,'#ad946b'))]
    for(const u of lab.units)for(const [x,y] of u.seats){
      pieces.push(poly(corners({x:[x-.25,x+.25],y:[y-.25,y+.25]}),u.n,'#feefce'))
    }
    const bounds=new maplibregl.LngLatBounds()
    p.terreno.poligono.map(xy).forEach(pt=>bounds.extend(pt))
    try{
      map=new maplibregl.Map({container:root.current,attributionControl:false,maxZoom:24,bounds,fitBoundsOptions:{padding:15},
        style:{version:8,sources:{site:{type:'geojson',data:{type:'FeatureCollection',features:pieces},maxzoom:23,tolerance:0}},
          layers:[{id:'sand',type:'background',paint:{'background-color':'#f6f4ed'}},
            {id:'plan',type:'fill',source:'site',paint:{'fill-color':['get','color'],'fill-outline-color':'#f7f1e4'}}]}})
      map.on('load',()=>{if(root.current)root.current.dataset.ready='yes'})
      map.on('click','plan',event=>{
        const num=event.features.find(f=>f.properties.num)?.properties.num
        if(num)pick(+num)
      })
      map.on('error',()=>error(true))
    }catch{error(true)}
    return ()=>map?.remove()
  },[n,rows])
  return <figure class="lab">{fail?<p>Mapa no disponible. Usa Planta.</p>:<div class="plot" ref={root}/>}</figure>
}
function Cutout({depthImage,depth}){
  const [mode,set]=useState(0)
  return <>
    <figure class={'isolate preview-'+mode}>
      <img class="depth" src={mode?lab.files['recorte.png']:depthImage} alt={mode?'Recorte automático del conjunto':'Mapa de profundidad relativa'}/>
    </figure>
    <div class="season crop">{['Profundidad','Fondo claro','Fondo oscuro'].map((label,i)=>
      <button data-matte={i} aria-pressed={mode===i} onClick={()=>set(i)}>{label}</button>)}</div>
    {mode===0&&<div class="cutoutNote">Depth Anything V2 Small · Lo más cercano se ve claro. Profundidad relativa sin escala métrica. Correlación de Spearman con {depth.result.rays} puntos de la escena {depth.result.spearman.toFixed(3)}.</div>}
    {mode!==0&&<div class="cutoutNote">BiRefNet · Revisa bordes, plantas y alberca antes de usar el recorte.
      <a download="recorte.png" href={lab.files['recorte.png']}>Descargar PNG transparente</a></div>}
  </>
}
function tools({n,pick}){
  const u=find(n)
  const [sound,enable]=useState(false)
  const alt=lab.alt.building
  return <details id="lab"><summary>Estudio 3D y descargas</summary>
    <p><b>{u.zones.length} niveles</b> · {u.seats.length} asientos de ejemplo en la terraza de planta baja.</p>
    <p>Apertura del encuadre hacia el mar por nivel, de abajo arriba</p>
    <div class="stats">{u.view.map((v,i)=><span>N{i+1} · {v.toFixed(1)} %</span>)}</div>
    <p class="muted">Prueba con rayos sobre la maqueta. Falta el entorno real. La silueta de IA coincide un {(u.iou*100).toFixed(1)} % con la proyección aproximada de este módulo.</p>
    {!!u.similar.length&&<><small>Medidas similares</small>{u.similar.map(id=><button data-like={id} onClick={()=>{pick(id);if(sound)tone(id)}}>Condo {id}</button>)}</>}
    <button id="sound" aria-pressed={sound} onClick={()=>{if(!sound)tone(n);enable(!sound)}}>Audio</button>
    <p>Colores base de la maqueta</p><div class="swatches">{lab.palette.map(c=><i title={c.name+' · nodo '+c.keys.join(', ')+' · '+c.properties.join(' · ')} style={{backgroundColor:c.hex}}/>)}</div>
    <p>{lab.free.toFixed(2)} m² libres según el croquis. Alternativa conceptual de Verdugo para comparar volúmenes, {alt.width} × {alt.depth} m en {alt.levels} niveles.</p>
    <p>Maqueta volumétrica a escala 1:{lab.inspection.scale} · {lab.inspection.dimensions.map(x=>x.toFixed(1)).join(' × ')} mm. El STL está en el paquete técnico.</p>
    {lab.plus&&<p>La especificación IDS recoge {lab.plus.ids.matched} nombres verificados en el IFC. Es un control interno de nombres por módulo y nivel.</p>}
    {lab.plus?.retopo&&<p>La nube LAS conserva {lab.plus.cloud.points.toLocaleString('es-MX')} puntos en metros locales. El OBJ editable tiene {lab.plus.retopo.quads.toLocaleString('es-MX')} cuadriláteros y cubre el {(100*lab.plus.retopo.coverage).toFixed(2)} % de las muestras. Usa terreno.glb para ver la malla original.</p>}
    <div class="downloads">{Object.entries(lab.files).map(([file,href])=><a href={href as string} download={file}>{file}</a>)}</div>
    <p class="muted">Archivos para estudio. El mobiliario es una capa de prueba independiente.</p>
  </details>
}
export default {Cutout,plus:!!lab.plus,effects,tools,furniture,Detail,Plot,Journey,FieldNote,field:lab.walk.field}
