"""Build a self-contained, filterable Spanish ledger using checked receipts only."""
import html
import json
from pathlib import Path
from statistics import median
from forge.registry import check
from forge.report import augment
from inventory import inventory

def render(proof):
    check(proof)
    book=augment(inventory(finish=False),proof)
    audits=json.loads((Path(__file__).parent/'evidence/mobile-product.json').read_bytes())
    if (len(audits['runs'])!=3 or any(r['sha256']!=proof['viewer'] or r['blocked'] for r in audits['runs'])
            or median(r['performance'] for r in audits['runs'])!=audits['median']):
        raise ValueError('Auditoría de otra versión')
    scores=', '.join(str(r['performance']) for r in audits['runs'])
    counts=book['counts']
    rows=[]
    for r in book['rows']:
        state=r['state']
        use=r['use']
        label={'prueba local':'Cadena base','componente probado':'Componente'}[state]
        kind={'prueba local':'base','componente probado':'part'}[state]
        esc=lambda v:html.escape(str(v),quote=True)
        rows.append(f"""<article data-state="{kind}">
          <div class="meta">{r['entry']:03} · {label}</div><h3>{esc(r['repository'])}</h3>
          <p>{esc(use)}</p><div class="foot"><span>{esc(r['stage'] or '')}</span>
          <a href="{esc(r['reference_license'])}" rel="noreferrer" target="_blank">{esc(r['header_family'])} ↗</a></div>
          </article>""")
    c=proof['control']
    return """<!doctype html><html lang="es-MX"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Verdugo Digital · Pruebas 3D</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#193937;background:#f7f5ee;font:16px/1.5 system-ui,sans-serif}
header{background:#143734;color:#f8f6ed;padding:38px 6vw}h1,h2{font:normal clamp(38px,6vw,72px)/1.04 Georgia,serif;letter-spacing:-.04em;margin:14px 0}h2{font-size:32px}p{max-width:800px}
small,.meta{letter-spacing:.12em;text-transform:uppercase;font-size:11px;font-weight:650;color:#f3bd8c}
main{padding:20px 6vw 60px;max-width:1660px;margin:auto}aside{display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:14px}
aside div{border-top:1px solid #b7bfaf;padding:10px 0}strong{display:block;font:36px Georgia;color:#9a5025}
section{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,310px),1fr));gap:13px}
article{padding:18px;background:#fffef9;border:1px solid #dfe0d8;border-radius:12px;display:flex;flex-direction:column;overflow-wrap:anywhere}article[hidden]{display:none}
h3{font-size:17px;margin:5px 0 0}article p{font-size:14px;margin:8px 0 20px}.meta{color:#52746b}article[data-state="part"] .meta{color:#975222}
.foot{margin-top:auto;border-top:1px solid #eee8db;padding-top:10px;display:flex;justify-content:space-between;font-size:13px;gap:12px}a{color:inherit}
nav{position:sticky;top:0;background:#f7f5ee;display:flex;gap:8px;flex-wrap:wrap;padding:12px 0;align-items:center}
input,select{padding:12px;border:1px solid #b6beb5;border-radius:8px;background:white;font:inherit;min-width:0;color:inherit}input{flex:2 1 190px}select{flex:1}output{font-size:13px}
summary{cursor:pointer;font-weight:600}details{margin:13px 0}li{margin:6px 0}code{overflow-wrap:anywhere;font-size:12px}
</style></head><body><header><small>Verdugo Digital · 3D · Prueba local</small>
<h1>161 fuentes activas</h1><p>La cadena original usa 137 fuentes. El taller incorpora funciones específicas de otras 24.
Las fichas detallan qué hizo cada una. El conteo incluye herramientas, preparación, pruebas y código parcial.</p></header>
<main><aside>"""+''.join(f'<div><strong>{counts[k]}</strong>{title}</div>' for k,title in
         [('prueba local','En la base'),('componente probado','Por componente')])+f"""</aside>
<h2>Resultados de la prueba</h2>
<p>El navegador móvil simulado abrió {c['units']} fichas y el taller colocó una pieza en {c['placed']} terrazas.
También se colocó la pieza en las {c['single']} terrazas de un solo módulo.
Se verificaron {len(c['downloads'])} descargas, sin solicitudes HTTP ni excepciones de página. Se reabrió el estudio con el inventario, la selección y el perfil editados.
El ZIP tiene {c['zipEntries']} archivos, entre ellos un GLB que reúne edificio, predio, jardín e inventario.
El GLB de 0.67 m coincidió con los 670 mm del STL y del DXF.</p>
<details><summary>Mediciones y límites</summary>
<ul><li>La aplicación pesa {proof['bytes']/1e6:.2f} MB. La auditoría de compilación con Lighthouse móvil obtuvo {proof['performance']}/100 de rendimiento y {proof['accessibility']}/100 de accesibilidad. En tres repeticiones con el mismo archivo se obtuvieron {scores} puntos de rendimiento. Mediana de {audits['median']}/100. La meta de 90 sigue pendiente de forma sostenida.</li>
<li>La muestra sintética produjo {proof['voxels']} vóxeles de superficie y {proof['mesh']['faces']} triángulos. El cuerpo es un sólido de revolución cerrado.</li>
<li>Se registraron {proof['matches']} correspondencias entre dos versiones del mismo render. La reproyección de la cámara virtual tuvo un error máximo de {proof['projection_px']:.5f} px.</li>
<li>El video decodificado obtuvo un PSNR mínimo de {proof['video']['min_psnr']:.2f} dB sobre {proof['video']['frames']} cuadros. Mide la compresión, sin calificar el realismo.</li>
<li>Falta la captura continua del terreno y una distancia medida. El ensayo usa vistas sintéticas, cotas aproximadas y estados comerciales de prueba.</li>
<li>Sin medir en Android físico. Falta probar generación neuronal completa de objetos, escenas y videos, comparación LPIPS y flujo integral desde MCP.</li>
<li>La familia de licencia corresponde a la referencia fijada. Para cada uso se deben revisar también los pesos, los recursos de terceros y los avisos de distribución.</li></ul>
<p>SHA-256 de Verdugo 3D</p><code>{proof['viewer']}</code></details>
<nav><input type="search" id="q" aria-label="Buscar" placeholder="Buscar función o repositorio"><select id="type" aria-label="Estado">
<option value="">Todos</option><option value="part">Componentes</option><option value="base">Cadena base</option></select>
<output id="count">161 fichas</output></nav><section>"""+''.join(rows)+"""</section></main>
<script>const q=document.getElementById('q'),filter=document.getElementById('type')
function show(){let n=0;for(const a of document.querySelectorAll('article')){
a.hidden=!!((filter.value&&filter.value!==a.dataset.state)||!a.textContent.toLowerCase().includes(q.value.toLowerCase().trim()))
if(!a.hidden)n++}document.getElementById('count').textContent=n+' fichas'}
q.oninput=filter.onchange=show</script></body></html>"""
