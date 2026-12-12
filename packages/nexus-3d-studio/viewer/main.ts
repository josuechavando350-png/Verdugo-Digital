const byId = (id: string) => document.getElementById(id)!
const buttons = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-tab]'))
let viewer: Promise<() => void> | undefined
const notes = {hero:'Vista de ambientación con terraza y alberca frente al mar.',
  model:'Arrastra para girar el edificio. Acerca o aleja con dos dedos.',
  plan:'Planta de acceso. Consulta el PDF A3 para imprimir a escala.'}
buttons.forEach(button => button.addEventListener('click', async () => {
  const tab = button.dataset.tab as keyof typeof notes
  buttons.forEach(b => {
    b.setAttribute('aria-pressed',String(b===button))
    byId(b.dataset.tab!).hidden=b!==button
  })
  byId('note').textContent=notes[tab]
  byId('reset').hidden=true
  byId('guide').hidden=true
  byId('msg').textContent=''
  if(tab==='plan') (byId('plan') as HTMLImageElement).src='./planta.png'
  if(tab!=='model') return
  byId('msg').textContent='Cargando geometría…'
  try {
    viewer ??= import('./orbit').then(m=>m.openModel(byId('model') as HTMLCanvasElement))
    const reset = await viewer
    if(!byId('model').hidden){
      byId('msg').textContent=''
      byId('reset').hidden=false
      byId('guide').hidden=false
      byId('reset').onclick=()=>{
        reset()
        ;(byId('tour') as HTMLInputElement).value='0'
      }
      window.dispatchEvent(new Event('resize'))
    }
  } catch {
    viewer=undefined
    if(!byId('model').hidden) byId('msg').textContent='No se pudo abrir el modelo. Comprueba WebGL 2 o descarga el archivo GLB.'
  }
}))

const media=document.body.dataset.video
if (media) {
  const video=document.querySelector('video')!
  const slider=byId('seek') as HTMLInputElement
  video.src=media
  byId('clip').hidden=false
  const scrub=(fraction:number)=>{
    video.pause()
    const set=()=>{video.currentTime=Math.round(fraction*95)/24}
    if(video.readyState===0){
      video.addEventListener('loadedmetadata',set,{once:true})
      video.preload='auto'
    }else set()
  }
  slider.oninput=()=>scrub(slider.valueAsNumber/95)
  video.ontimeupdate=()=>{if(!video.paused) slider.value=String(Math.round(24*video.currentTime))}
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    import('lenis').then(({default:Lenis})=>{
      const lenis=new Lenis({autoRaf:true,smoothWheel:true})
      lenis.on('scroll',()=>{
        const rect=byId('clip').getBoundingClientRect()
        if(rect.top>innerHeight || rect.bottom<0 || !video.paused) return
        const progress=Math.min(1,Math.max(0,(innerHeight*.22-rect.top)/(rect.height-innerHeight*.74)))
        if (video.readyState>0) {scrub(progress);slider.value=String(Math.round(progress*95))}
        else video.preload='auto'
      })
    })
  }
}
