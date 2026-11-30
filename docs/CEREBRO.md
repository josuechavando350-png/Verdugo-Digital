# Cerebro de marketing · v0.27

El cerebro vive en `verdugo/cerebro`. Reúne investigación publicada sobre
neuroforecasting, viralidad, efectividad publicitaria y reglas de las
plataformas, y la convierte en herramientas que corren hoy sin instalar nada:
buscar fichas, revisar una pieza, pronosticar con conducta temprana y armar un
plan de contenido.

Es código original con biblioteca estándar de Python. No suma piezas al
catálogo de 300, no integra el catálogo archivado `sources/cerebro-150.json`
(eso sigue cerrado según `AGENTS.md`), no usa red, no escribe en SQLite y no
necesita `--config`.

## Qué hace y qué no hace

| Hace | No hace |
|---|---|
| Guarda 40 fichas, cada una con fuente, tipo de evidencia y límite | No mide actividad cerebral; el neuroforecasting real requiere resonancia magnética |
| Revisa un texto contra 21 reglas y dice qué falta | No predice alcance, viralidad ni ventas |
| Calcula qué tan probable es que cada variante tenga la tasa más alta | No corrige públicos u horarios distintos ni conteos mal tomados |
| Calcula el alcance necesario para ver una diferencia | No convierte envíos o clics en ingresos |
| Arma un plan de piezas, pruebas y métricas | No publica, no envía mensajes y no inicia campañas |

Ningún resultado comercial se ha observado todavía con el cerebro. La frase
correcta para venderlo es «diseño apoyado en hallazgos de neuroforecasting y
pronóstico con datos tempranos», no «neuroforecasting».

## Usarlo

Desde la terminal, en computadora o en Termux:

```sh
python -m verdugo cerebro estado
python -m verdugo cerebro buscar "envíos instagram"
python -m verdugo cerebro buscar --tema neuro
python -m verdugo cerebro ficha neuro-arranque-video
python -m verdugo cerebro revisar '{"canal":"video-corto","marca":"Mi marca","texto":"..."}'
python -m verdugo cerebro pronostico '{"variantes":[{"nombre":"A","exitos":12,"total":400},{"nombre":"B","exitos":27,"total":410}]}'
python -m verdugo cerebro muestra '{"tasa_base":0.03,"mejora_relativa":0.5}'
python -m verdugo cerebro plan '{"objetivo":"ambos","canales":["instagram","tiktok","whatsapp"]}'
python -m verdugo cerebro panel --out cerebro.html
```

Las entradas aceptan JSON en línea o `@ruta.json`, igual que el resto del CLI.

Desde Claude o ChatGPT con el servidor MCP (`python -m verdugo mcp`), cuatro
herramientas de solo lectura: `verdugo_cerebro_buscar`,
`verdugo_cerebro_revisar`, `verdugo_cerebro_pronostico` y
`verdugo_cerebro_plan`. No tocan datos de clientes ni el interruptor por
cliente.

Desde el teléfono: `cerebro panel` genera un solo archivo HTML con los mismos
datos y un motor en JavaScript gemelo del de Python. Funciona sin servidor y lo
que se escribe en él se queda en el dispositivo.

### Canales de `revisar`

`video-corto`, `anuncio-video`, `publicacion`, `landing`, `mensaje` y
`busqueda`. Para `busqueda` se envían `titulos` y `descripciones` (texto con
una línea por elemento o lista) en lugar de `texto`.

Cada punto revisado devuelve `estado` (`cumple`, `parcial`, `falta`, `alerta`,
`sin-dato` o `info`), el mensaje, la evidencia hallada en el texto, las fichas
que lo respaldan y `origen`: `evidencia` cuando hay estudio detrás o `casa`
cuando es regla propia. La detección es léxica: reconoce palabras y frases, no
entiende el sentido. Úsala como lista de verificación.

### Cómo leer `pronostico`

Se cuentan dos números por variante: la conducta (`exitos`) y el alcance
(`total`). El cerebro parte de no saber nada (previa uniforme), calcula la
distribución de cada tasa y devuelve la probabilidad de que cada variante sea
la más alta y un rango creíble al 95 %. Decide así:

- `faltan-datos`: alguna variante tiene menos alcance que `minimo` (100 por defecto).
- `ganadora`: la mejor llega a `umbral` (0.95 por defecto).
- `ventaja`: va adelante con 0.80 o más, sin ser concluyente.
- `sin-diferencia`: nada claro; conviene probar variantes más distintas.

Es la forma honesta de aplicar el hallazgo central del neuroforecasting: lo
que la gente declara no anticipa a la multitud, la conducta temprana sí da
información.

## Cómo crece

Los datos están en `verdugo/cerebro/datos/`:

- `conocimiento.json`: las fichas.
- `reglas.json`: léxicos y reglas de revisión.
- `plan.json`: objetivos, canales, bases, pilares y textos del pronóstico.

Para agregar una ficha:

1. Leer la fuente original. No se cita lo que no se leyó.
2. Escribir el principio con palabras propias, la forma de aplicarlo, cómo
   medirlo y hasta dónde llega.
3. Elegir el tipo de evidencia con honestidad. Una cifra publicada por quien
   vende el espacio publicitario es `dato-de-proveedor`.
4. Ejecutar `python -m verdugo cerebro estado`: `problemas` debe quedar vacío.

Para cambiar una regla o un cálculo hay que cambiarlo en dos lugares, el
módulo de Python y `web/cerebro.js`. `tests/test_cerebro_panel.py` compara
ambos con los mismos casos y falla si difieren.

## Pruebas

```sh
python -m unittest tests.test_cerebro tests.test_cerebro_panel -v
```

Cubren integridad de datos, cada tipo de regla, el pronóstico contra la
fórmula cerrada de comparación de dos tasas, el plan, el CLI, las cuatro
herramientas MCP y la paridad entre Python y el panel. La paridad necesita
Node.js; si no está instalado, esa prueba se omite y lo dice.

## Temas cubiertos

Neuroforecasting y neuromarketing, por qué se comparte el contenido, cómo
crecen las marcas, creatividad que funciona, cómo recomiendan las plataformas,
búsqueda y mapa de Google, sitio web, respuesta y cierre, audiencia en México
y medición. Cada ficha enlaza su fuente; la lista completa sale con
`python -m verdugo cerebro buscar --tema <tema>`.
