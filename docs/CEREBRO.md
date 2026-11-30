# Cerebro de marketing · v0.27

El cerebro vive en `verdugo/cerebro`. Reúne investigación publicada sobre
neuroforecasting, viralidad, efectividad publicitaria y reglas de las
plataformas, y la convierte en herramientas que corren hoy sin instalar nada:
buscar fichas, revisar una pieza, calificarla con un modelo que debe citar el
texto, reescribirla en bucle con reglas duras, pronosticar con conducta
temprana, armar un plan, recordar a cada cliente, aprender de sus pruebas y
medirse contra calificaciones humanas.

Es código original con biblioteca estándar de Python. No suma piezas al
catálogo de 300, no integra el catálogo archivado `sources/cerebro-150.json`
(eso sigue cerrado según `AGENTS.md`), no usa red, no escribe en SQLite y no
necesita `--config`.

## Qué hace y qué no hace

| Hace | No hace |
|---|---|
| Guarda 40 fichas, cada una con fuente, tipo de evidencia y límite | No mide actividad cerebral; el neuroforecasting real requiere resonancia magnética |
| Revisa un texto contra 21 reglas y dice qué falta | No predice alcance, viralidad ni ventas |
| Deja que Claude o ChatGPT califiquen y verifica cada cita contra el texto | No llama a ningún modelo por su cuenta: el modelo lo pone quien lo opera |
| Valida cada borrador: sin promesas, límites, marca, palabras prohibidas, cifras inventadas | No garantiza que el borrador venda; garantiza que no rompe esas reglas |
| Aprende qué arranque, ángulo o formato gana en las pruebas cerradas de cada cliente | No convierte conducta en ventas ni corrige pruebas mal hechas |
| Mide su acuerdo con piezas calificadas a mano | El banco semilla no es humano: solo sirve para probar el código |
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

Desde Claude o ChatGPT con el servidor MCP (`python -m verdugo mcp`), nueve
herramientas: ocho de solo lectura (`verdugo_cerebro_buscar`, `_revisar`,
`_pronostico`, `_plan`, `_juez`, `_escritor`, `_cliente`, `_ads`) y
`verdugo_cerebro_registrar`, que previsualiza por omisión y solo escribe el
estado local con `execute` y rol operador. Ninguna toca el interruptor por
cliente ni registra pagos.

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

## Juez con citas verificadas (v0.27)

El modelo opina; el código verifica. `juez.rubrica` arma la instrucción con las
reglas que requieren juicio (arranque, emoción, utilidad, historia, acción,
motivo para enviar, datos concretos, mensaje personal y, en búsqueda, variedad y
especificidad) más la búsqueda de promesas y los atributos de la pieza.
`juez.verificar` recibe la respuesta del modelo y:

- acepta un `cumple` o `parcial` solo si trae al menos una cita de dos palabras
  o más (o una palabra de cinco letras o más) que exista tal cual en la pieza,
  sin importar mayúsculas, acentos ni puntuación;
- si la cita no existe, rechaza ese juicio y deja la revisión por palabras;
- acepta un `falta` sin cita;
- marca alerta de promesa solo con cita verificada;
- deja en manos del código la marca, los límites de caracteres, la duración y
  el largo de las frases.

Cada punto dice su `fuente` (`modelo`, `lexico` o `codigo`) y el resultado trae
`verificacion` con aceptadas, rechazadas, ignoradas y desacuerdos.

```sh
python -m verdugo cerebro juez '{"pieza": {"canal": "video-corto", "texto": "..."}}'
python -m verdugo cerebro juez '{"pieza": {...}, "veredicto": {...respuesta del modelo...}}'
```

## Escritor en bucle

`escritor.encargo` arma la instrucción de reescritura con el perfil del
cliente, lo que falló antes, lo pendiente y los principios de las fichas.
`escritor.validar` decide si el borrador pasa. Falla si:

- promete resultados;
- en búsqueda, pasa límites de caracteres o de cantidad;
- falta la marca;
- usa palabras prohibidas del perfil;
- trae cifras que no están en la pieza ni en el perfil (las que van entre
  corchetes son datos pendientes y no cuentan);
- cumple menos puntos que la pieza original.

El bucle lo corre quien tiene el modelo: el panel con Claude hace hasta tres
rondas y se queda con la mejor; por MCP el propio modelo llama a
`verdugo_cerebro_escritor` con `borrador` y repite con `fallas`.

## Memoria por cliente

El tenant es el cliente. `cerebro registrar` previsualiza por omisión y escribe
con `--execute` y rol `operator`:

```sh
python -m verdugo cerebro registrar '{"tipo":"perfil","perfil":{"marca":"...","datos":["..."],"prohibidas":["..."]}}' --execute
python -m verdugo cerebro registrar '{"tipo":"prueba","prueba":{"id":"p1","dataset":"real","canal":"instagram","metrica":"envíos","variantes":[{"nombre":"A","atributos":{"arranque":"pregunta"}},{"nombre":"B","atributos":{"arranque":"dato"}}]}}' --execute
python -m verdugo cerebro registrar '{"tipo":"resultado","prueba":"p1","conteos":{"A":{"exitos":30,"total":400},"B":{"exitos":12,"total":400}}}' --execute
python -m verdugo cerebro registrar '{"tipo":"cerrar","prueba":"p1"}' --execute
python -m verdugo cerebro cliente
python -m verdugo cerebro exportar --out cliente.json
python -m verdugo cerebro importar @cliente.json --execute
```

Los conteos acumulados no pueden bajar y una prueba cerrada no cambia. Cada
escritura deja un evento sin textos de terceros. `dataset` es obligatorio:
lo `demo` no cuenta para el aprendizaje salvo que se pida. El archivo exportado
contiene datos del cliente y no va a Git.

## Aprendizaje

Dentro de cada prueba cerrada se centra la tasa de cada variante en log de
momios, para quitar el efecto del canal y del día. Con eso se estima el efecto
de cada atributo con un modelo normal jerárquico: el global se encoge hacia
cero (desviación previa 0.5) y el de cada cliente hacia el global (0.35). Se
recomienda o se desaconseja un valor solo con dos pruebas o más y 80 % de
probabilidad. Es una aproximación: ignora la correlación entre variantes de la
misma prueba. En Python el aprendizaje usa solo las pruebas del tenant; en el
panel se agrupan los clientes del mismo operador.

## Google Ads

`cerebro ads` compara las campañas importadas con `ads-import` usando el
pronóstico: conversiones entre clics (redondeadas hacia abajo) o clics entre
impresiones. Los nombres de campaña no se guardan; si se pasan en `nombres`, se
convierten a la misma huella solo para etiquetar el resultado. Las conversiones
de plataforma no son ventas confirmadas.

## Banco de evaluación

`cerebro banco` mide acuerdo por regla y kappa de Cohen entre etiquetas y
sistema. Sin `resultados` mide la revisión por palabras; con `resultados`
(salidas de `juez`) mide al modelo verificado. `datos/banco-semilla.json` trae
12 piezas etiquetadas por Claude para probar el código: con ellas la revisión
por palabras coincide 69 % (kappa 0.49), y las diferencias son justo las
paráfrasis que no reconoce. Esa cifra no mide calidad real; la real sale con
150 piezas o más calificadas por una persona en el panel.

## Panel

`cerebro panel` genera el panel en un solo HTML. Publicado como artefacto con
las capacidades `sample`, `db` y `user`, Claude califica y reescribe dentro del
panel y los clientes, pruebas, banco y rastro se guardan en el espacio privado
del usuario. Abierto como archivo suelto, funciona igual con la opción a mano
(copiar la instrucción a Claude o ChatGPT y pegar la respuesta) y guarda en el
dispositivo.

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
python -m unittest tests.test_cerebro tests.test_cerebro_panel tests.test_cerebro_juez -v
```

Cubren integridad de datos, cada tipo de regla, el pronóstico contra la
fórmula cerrada de comparación de dos tasas, el plan, el juez, el escritor, el
aprendizaje, el banco, la memoria por cliente, el CLI, las nueve herramientas
MCP y la paridad entre Python y el panel. La paridad necesita
Node.js; si no está instalado, esa prueba se omite y lo dice.

## Temas cubiertos

Neuroforecasting y neuromarketing, por qué se comparte el contenido, cómo
crecen las marcas, creatividad que funciona, cómo recomiendan las plataformas,
búsqueda y mapa de Google, sitio web, respuesta y cierre, audiencia en México
y medición. Cada ficha enlaza su fuente; la lista completa sale con
`python -m verdugo cerebro buscar --tema <tema>`.
