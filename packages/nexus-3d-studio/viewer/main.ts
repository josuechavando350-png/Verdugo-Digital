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
      byId('reset').onclick=reset
      window.dispatchEvent(new Event('resize'))
    }
  } catch {
    viewer=undefined
    if(!byId('model').hidden) byId('msg').textContent='No se pudo abrir el modelo. Comprueba WebGL 2 o descarga el archivo GLB.'
  }
}))
