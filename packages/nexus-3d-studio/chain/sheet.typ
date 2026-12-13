#set page(paper: "a4", margin: 18mm, footer: text(size: 8pt, fill: rgb("#455f5b"))[VERDUGO DIGITAL   /   3D     +     REVISIÓN INTERNA   ·   DATOS DE PRUEBA])
#set text(font: "DejaVu Sans", size: 10pt, fill: rgb("#153936"), lang: "es")
#let data = json("catalog.json")
#let stats = json("exchange.json")
#let geom = json("geometry.json")
#let amber = rgb("#a14b1d")
#text(size: 9pt, fill: amber, weight: "bold", tracking: 1pt)[ESTUDIO DE CONJUNTO    /    CONTROL LOCAL]
#v(3mm)
#text(font: "DejaVu Serif", size: 26pt)[Revisión de la maqueta]
#v(4mm)
#grid(columns: (1fr,1fr,1fr), gutter: 4mm,
  [*#geom.solids* piezas CAD], [*#stats.rooms* espacios], [*#calc.round(geom.ground.free_m2,digits:2) m²* libres])
#v(5mm)
#table(
  columns: (1fr,1.2fr,1.2fr,1fr,1.2fr), align: (left, right, right, right, right),
  inset: 6pt, stroke: none, fill: (x,y)=>if y==0 {rgb("#d9e4df")} else if calc.odd(y) {rgb("#f1f4f1")},
  table.header([Módulo], [Interior], [Terraza], [Asientos], [Silueta]),
  ..data.map(row=>(
    [#row.n],[#calc.round(row.interior_m2,digits:2) m²],[#calc.round(row.terraza_m2,digits:2) m²],
    [#row.seats.len()],[#calc.round(row.iou*100,digits:1) %]
  )).flatten()
)
#v(5mm)
*Cómo leer las cifras*

Las superficies son brutas por planta. Los asientos corresponden a una prueba de distribución en planta baja. El porcentaje mide el área de intersección de dos siluetas sobre su unión. Compara una predicción de IA con una proyección aproximada de la geometría, sin medición de campo.
#v(4mm)
#text(fill: amber, weight: "bold")[Antes de entregar al cliente]

Confirmar linderos, alturas, niveles, traslapes, estatus y precios por unidad. Contrastar la maqueta con una grabación continua y una distancia real. La representación es conceptual y requiere revisión profesional para uso constructivo.
