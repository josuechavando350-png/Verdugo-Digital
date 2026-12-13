"""Small, standalone status view. All private fields stay out of the inventory."""
from html import escape
from .registry import IN_RUN,EXTERNAL

NAMES={'motion':'Cámara y animación', 'sun':'Sol en terrazas', 'garden':'Vegetación', 'matte':'Recorte de IA',
       'las':'Nube de puntos LAS', 'quads':'Superficie editable', 'viewer':'Visor ampliado',
       'interaction':'Controles móviles', 'audit':'Carga sin red', 'shutters':'Celosías', 'ids':'Nombres IFC',
       'estate':'Maqueta y planos','geometry':'Geometría y superficies','zones':'Espacios',
       'layout':'Distribución y física','light':'Luz y materiales','semantic':'Máscaras de IA',
       'terrain':'Malla del terreno','exchange':'Archivos y validación','bim':'Modelo BIM',
       'catalog':'Fichas y datos','routes':'Consultas locales','web':'Visor','offline':'Prueba móvil',
       'contract':'Control de calidad','delivery':'Copia local','survey':'Levantamiento de prueba',
       'plot':'Intercambio DWG','fit':'Ajuste de color','performance':'Rendimiento móvil',
       'miniature':'Modelo físico','inspect':'Revisión de escenas y terreno','walk':'Recorrido de venta'}

def render(ledger,evidence):
    if not evidence.get('extension') and ledger['chain']>len(IN_RUN):
        from inventory import inventory
        ledger=inventory(extended=False)
    active=set(evidence['ids'])
    separate=(set(IN_RUN)|set(EXTERNAL))-active
    included=[r for r in ledger['rows'] if r['entry']==r['canonical'] and r['state']!='excluido']
    if len(included)!=len(active)+len(separate)+ledger['unverified']:
        raise ValueError('Catálogo incoherente')
    counts={r['state']:sum(v['state']==r['state'] for v in included) for r in included}
    buckets={'all':('Todos',len(included)),'chain':('En cadena',len(active)),'single':('Por separado',len(separate)),
             'waiting':('Sin integrar',ledger['unverified'])}
    buttons=''.join(f'<button data-key="{k}" aria-pressed="{str(k=="all").lower()}">{name} · {count}</button>'
                    for k,(name,count) in buckets.items())
    cards=[]
    for row in sorted(included,key=lambda item:(item['canonical'] in active,item['canonical'] in separate,item['canonical'])):
        n=row['canonical']
        key='chain' if n in active else 'single' if n in separate else 'waiting'
        stage=NAMES.get(row['stage'],row['stage'])
        proof=evidence['artifacts'].get(row['stage']) if n in active else None
        detail=(f'Etapa registrada · SHA-256 {proof}' if proof else
                ('Prueba de otra ruta · '+row['evidence'] if n in separate else 'Sin resultado ejecutado'))
        status={'chain':'En cadena','single':'Prueba separada','waiting':row['state'].capitalize()}[key]
        cards.append(f"""<article data-state="{key}"><div><small>#{n:03d} · {escape(status)}</small>
        <h2>{escape(row['repository'])}</h2></div><div><p>{escape(row['use'])}</p>
        <p class="sub">{escape(stage)}</p><details><summary>Ver referencia y evidencia</summary>
        <p><a href="{escape(row['reference_license'])}" rel="noopener noreferrer" target="_blank">Licencia de referencia · {escape(row['header_family'])}</a></p>
        <code>{escape(detail)}</code></details></div></article>""")
    mode={'demo':'Terreno simulado','capture':'Captura sin verificar en campo','plan':'Solo plano'}[evidence['mode']]
    steps=len(evidence['artifacts'])
    trip=f"""<section class="brief"><small>{mode} · {steps} etapas</small>
    <h2>Del plano a la ficha de venta</h2>
    <p>La prueba vinculó {evidence['cad_contours']} contornos de CAD, {evidence['zones']} zonas y {evidence['units']} fichas. Comprobó la cámara en {evidence['camera_stops']} paradas y descargó {evidence['verified_downloads']} archivos desde el visor.</p>
    <p>Se verificaron la edición del inventario, la apertura de una copia en otro navegador y la ausencia de solicitudes externas.</p>
    <p><b>{evidence['contracts_passed']} controles superados</b> · {evidence['outputs']} archivos verificados en la cadena. La maqueta física, el levantamiento real y la prueba en el teléfono del cliente siguen pendientes.</p>
    <details><summary>Consultar resultados por etapa</summary>
    <p>Las huellas SHA-256 identifican un archivo de muestra de cada etapa.</p>
    {''.join(f'<p>{escape(NAMES.get(k,k))}<br><code>{v}</code></p>' for k,v in evidence['artifacts'].items())}
    </details></section>"""
    if 'extension' in evidence:
        plus=evidence['extension']
        trip+=f'''<section class="brief"><small>Ampliación de la entrega verificada</small>
        <h2>{len(plus['added'])} integraciones adicionales</h2>
        <p>Se comprobaron los archivos de la cadena anterior y se reutilizó su render. La ampliación produjo {plus['outputs']} archivos y se probó en una pantalla móvil simulada.</p>
        <p>Se comprobaron {plus['names_matched']} nombres IFC. De {plus['banks']} grupos de celosías, {plus['limited']} toparon con otra pieza antes de 60°. El ensayo usa el croquis, sin tolerancias de obra.</p>
        <p>Se simularon {plus['rays']:,} rayos de sol con orientación supuesta. Se crearon {plus['plants']} jardineras y {plus['frames']} muestras de cámara. El recorte de IA requiere revisión de bordes.</p>
        <p>Chromium de laboratorio · Rendimiento {plus['performance']}/100 · Accesibilidad {plus['accessibility']}/100 · LCP {plus['lcp_ms']/1000:.2f} s · {plus['requests']} solicitudes externas.</p>
        <p>El uso de componentes de Potree, PDAL, Infinigen, ozz-animation, PyTorch3D y Warp es parcial. La ficha de cada proyecto describe exactamente la función utilizada.</p></section>'''
    counts_summary=f"{counts['revisión de pesos']} requieren revisión de pesos y {counts['reserva']} están en reserva."
    if counts.get('pendiente'):
        counts_summary+=f" Quedan {counts['pendiente']} pendientes de preparación."
    return '''<!doctype html><html lang="es-MX"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Verdugo Digital · 3D</title><style>
*{box-sizing:border-box}body{margin:0;background:#f7f6f0;color:#163739;font:16px/1.46 system-ui,sans-serif}
main{max-width:970px;margin:auto;padding:36px 5vw}header{background:#153937;color:white;padding:32px 0}
header main{padding-block:0}header p{max-width:64ch;color:#e1ece4}h1{font:normal clamp(36px,6vw,56px)/1.04 Georgia,serif;margin:14px 0}
small{font-size:11px;font-weight:750;text-transform:uppercase;letter-spacing:1.3px}header small{color:#ffc083}p{margin:4px 0 9px}
.brief{padding:17px 20px;margin-bottom:20px;border-radius:12px;background:#ebece2;overflow-wrap:anywhere}.brief h2{margin:6px 0 10px;font-size:22px}.brief small{color:#775236}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0}button,input{border:1px solid #a8bdb4;border-radius:9px;background:#fffefa;color:#143634;font:inherit;padding:11px 14px}
input{width:100%}button{font-size:14px;cursor:pointer}button[aria-pressed=true]{background:#153937;color:#fff}
article{padding:19px 0;border-top:1px solid #cad7cd;display:grid;grid-template-columns:40% 1fr;gap:20px;overflow-wrap:anywhere}
article[hidden]{display:none}h2{font-size:18px;line-height:1.26;margin:6px 0}a{color:#1e5c56}
[data-state=waiting] small{color:#934318}summary{cursor:pointer;font-size:14px}code,.sub{color:#536965;font-size:14px}#num{margin:18px 0 9px;color:#49615c}
@media(max-width:630px){article{grid-template-columns:1fr;gap:2px}main{padding-top:20px}button{flex:1 0 41%;padding-inline:6px}}
</style></head><body><header><main><small>Verdugo Digital  /  3D  ·  Prueba interna</small>
<h1>''' + str(len(active))+' de '+str(len(included))+''' en la cadena</h1>
<p>Se cuentan herramientas y bibliotecas por repositorio de origen. El recuento incluye pesos, preparación y pruebas. Es independiente de la calidad visual y de la autorización comercial.</p></main></header>
<main>'''+trip+'''<p>De las 200 entradas, 33 se repiten y 6 se excluyeron. De las que quedan sin prueba, '''+counts_summary+'''</p>
<nav>'''+buttons+'''</nav><input id="find" type="search" placeholder="Buscar por nombre, función o número" aria-label="Buscar">
<p id="num" aria-live="polite"></p>'''+''.join(cards)+'''
<script>
const cards=[...document.querySelectorAll("article")],buttons=[...document.querySelectorAll("button")]
let key='all'
const field=document.querySelector('#find')
const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
function update(){
 let count=0
 for(const c of cards){
  c.hidden=!((key==='all'||key===c.dataset.state)&&normalize(c.textContent).includes(normalize(field.value.trim())))
  if(!c.hidden)count++
 }
 document.querySelector('#num').textContent=count+' resultados'
}
buttons.forEach(b=>b.onclick=()=>{key=b.dataset.key;buttons.forEach(v=>v.setAttribute('aria-pressed',String(v===b)));update()})
field.oninput=update
update()
</script></main></body></html>'''
