# Nexus 3D Studio · rama 3D

Prueba de producción en CPU, separada del catálogo comercial y SQLite de Verdugo Digital, con una herramienta de previsualización en el MCP existente. La demostración base usa **Casa Marea**, un edificio ficticio de cuatro niveles. No contiene planos ni información de clientes. No despliega servicios, compra cómputo o activa cuentas.

## Ver la prueba

Una única escena genera dos representaciones del mismo edificio. CadQuery hace los sólidos y su teselado. El STEP alimenta la planta DXF. El dibujo reabierto produce el PDF vectorial. Blender lee el GLB maestro, incorpora escenografía, calcula la visibilidad del sol por vértice y entrega una variante GLB junto al archivo de trabajo de Cycles. El render EXR se filtra en luz lineal con OIDN y se convierte a PNG mediante AgX. La lámina combina esa imagen y la planta. La web carga los controles de Three.js solo cuando se abre el modelo.

- [Escena base](scene.yaml) y [variante de 600 mm](variante.yaml)
- [Lecturas, rendimiento y SHA-256 de las salidas](evidence.json)
- [Componentes y licencias](THIRD_PARTY.md) y [mapas de Poly Haven](assets.json)
- [Dos listas de 100 referencias](sources.csv)

El campo `canonical_id` remite a la primera aparición de cada repositorio. Hay 33 coincidencias por propietario y nombre sin distinguir mayúsculas, 67 incorporaciones y 167 proyectos únicos. Mapbox Earcut y su envoltorio de Python tienen repositorios distintos. El campo `old_reference_sha` identifica la revisión documental anterior, no una dependencia instalada. La mayoría de las referencias exclusivas de la primera lista quedan en reserva. OIDN y Basis Universal se usan en la demostración. Las restricciones del encargo prevalecen sobre la selección inicial. No se ejecuta el inventario ni se contabiliza como integración.

## Reproducir en un entorno de agente Linux x86-64

Se probaron Python 3.12, uv 0.13.13, Node 24, Blender 4.3.2 con Cycles y su importador glTF, Open Image Denoise 2.3.3 y Typst 0.15.1. También se necesitan FFmpeg y ffprobe 7.1.6 para texturas, video y captura, además de LibreDWG 0.15 para el formato DWG. Los programas externos se resuelven por PATH. Usar un navegador Chromium compatible mediante CHROME_PATH o la instalación de Playwright. Los binarios nativos no se ejecutan en el teléfono.

```sh
cd packages/nexus-3d-studio
uv sync --locked
npm ci --ignore-scripts --no-audit --no-fund
uv run --locked python n3d assets
uv run --locked python -m unittest -v test_studio test_intake test_capture
uv run --locked python n3d all
uv run --locked python n3d all variante.yaml
uv run --locked python compare.py
node portable.mjs out/costa-demo Casa-Marea.html
node verify-portable.mjs Casa-Marea.html
```

El HTML portátil integra la imagen, la planta y el GLB. Descargarlo y abrirlo en un navegador con JavaScript y WebGL 2. El ZIP web normal, en cambio, requiere un servidor HTTP. El recorrido QR de la lámina permanece desactivado si no se proporciona una URL pública en la variable opcional N3D_TOUR.

## Edición y controles

Editar `building.width` en metros en `scene.yaml` y repetir `n3d all`. Se acepta el subconjunto JSON de YAML 1.2, sin etiquetas, referencias ni claves duplicadas. Se validan dimensiones, niveles, cámara, reloj con zona y materiales. Por ahora solo se admite la plantilla rectangular con terraza.

Cada comando escribe en `out/<proyecto>/<etapa>/`. El manifiesto incluye hashes de los archivos, referencias a las entradas, versiones y tiempo. Los comandos individuales reconstruyen sus dependencias. `n3d check` examina las entregas existentes, rechaza cambios de escena y archivos alterados, y ejecuta Playwright y Lighthouse sobre el sitio local. Si se piden todas las salidas, `all` incluye ese control. Un error devuelve un estado de proceso distinto de cero. Los resultados anteriores nunca deben considerarse actuales si el proceso falla. La carpeta de salida es para uso local de confianza y una ejecución a la vez.

La comprobación geométrica abarca ancho y fondo de la envolvente. Se leen sólidos STEP, posiciones binarias GLB, polilíneas y cotas DXF, y segmentos vectoriales de la planta PDF A3 a 1:100. En documentos planos, la altura se lee como rótulo. La lámina no es un plano de obra. El mar, las plantas y el mobiliario pertenecen a la ambientación, no al sólido técnico. Lighthouse mide la entrada al sitio, no la tasa de cuadros 3D. La prueba portátil es independiente de la del sitio.

## Recorrido y texturas

Para regenerar el paquete con recorrido en una sola ejecución, añadir `"video"` al arreglo `outputs` de una copia de la escena y ejecutar `n3d all` con esa copia. Conservar el nombre del proyecto solo si se van a reemplazar sus salidas locales. El comando `video` por separado regenera también el modelo y la escena, por lo que obliga a regenerar las salidas dependientes antes del control. El MP4 se obtiene de 96 cuadros de Cycles al 50 % de la resolución del render, con 9 muestras por cuadro, OIDN y FFmpeg. No usa interpolación.

El GLB contiene la cámara animada, dos pistas y tres mapas KTX2 con escala métrica. El visor permite orbitar o recorrer la trayectoria de la cámara. En la página que lleva video, Lenis sincroniza el desplazamiento vertical con el MP4 y se respeta la preferencia de movimiento reducido. El control deslizante funciona por separado. Se cargan los datos de detect-gpu desde el paquete local. El codificador de Basis Universal se descarga solo con `n3d assets` y se verifican sus dos SHA-256 antes de usarlo. No se empaqueta el codificador en el visor.

## Entrada de planos y revisión

Desde la carpeta del módulo, con LibreDWG en PATH, estos comandos reproducen la revisión sintética. Para una revisión real, la persona responsable abre el HTML, comprueba el plano original y escribe las dos cotas en metros. El JSON de pruebas es exclusivo de la maqueta ficticia y se genera con Playwright.

```sh
uv run --locked python n3d plan-in out/costa-demo/plan-out/planta.pdf --project revision-verificada
mkdir -p out/review-test
node verify-review.mjs out/revision-verificada/plan-in/revisar.html out/review-test
uv run --locked python n3d confirm-plan out/costa-demo/plan-out/planta.pdf out/review-test/test-approval.json --project revision-verificada
uv run --locked python n3d plan-out out/revision-verificada/confirmado/*.yaml
```

La propuesta permanece separada del modelo. Contiene los contornos exteriores, sus dimensiones de envolvente y las cotas detectadas. Todas las medidas entran como inferidas. El archivo de decisión vincula el original y la propuesta por SHA-256, identifica el contorno y aporta las cotas confirmadas a mano. La escena generada conserva la decisión. Si se cambia el frente o el fondo, esa escena se rechaza hasta volver a confirmar. El JSON registra una acción explícita local, sin firma digital ni verificación de identidad. Cada nueva confirmación produce un archivo distinto. En un directorio con varias revisiones se debe pasar el nombre de archivo exacto a la siguiente etapa.

| Formato probado | Qué se extrae | Límite |
| --- | --- | --- |
| PDF vectorial | Trazados rectos cerrados, cotas rotuladas en metros y escala | Una página por vez con `--page`. Sin resolver curvas, vistas mixtas ni detalles anidados |
| PDF escaneado | Rectángulos de componentes de tinta | Usar `--scale 100` para 1 a 100 si se conoce. Sin escala no se inventan metros. Sin OCR |
| DXF | Polilíneas cerradas y anillos de segmentos LINE por capa, cotas lineales y unidades | Sin resolver bloques anidados ni corregir trazos abiertos |
| DWG | Conversión en carpeta temporal con dwg2dxf y lector DXF | Probado con R2010. Una conversión vacía se rechaza |
| IFC | Proyección horizontal de losas, espacios y cimentaciones representados | No reconstruye automáticamente muros ni huecos |

Para compilar los ejecutables externos de prueba se usó el archivo de fuentes de [LibreDWG 0.15](https://github.com/LibreDWG/libredwg/releases/download/0.15/libredwg-0.15.tar.xz) con la huella registrada en THIRD_PARTY.md.

```sh
./configure --disable-bindings --disable-docs --disable-python --disable-werror --disable-json --disable-shared CFLAGS='-O1 -g0'
make -j3 -C src
make -j3 -C programs dwg2dxf dxf2dwg
```

## Prueba de captura local

`uv run --locked python n3d capture toma.mp4 --project sitio --distance 2.4` sirve de ejemplo cuando existe una distancia real de 2.4 m entre dos puntos identificables. Se muestrean hasta dos minutos a dos cuadros por segundo. El control detecta falta de duración o escala, estima inmovilidad e informa cambios fuertes de luminancia. La salida se guarda en `out/sitio/capture-preflight`. El código de salida 2 indica que falta material. Si pasa, todavía se requiere revisar visualmente el solapamiento y marcar las referencias. No se envían imágenes a terceros.

## Terreno medible y gaussianas

La [prueba de reconstrucción](evidence/terrain.md) incluye comandos reproducibles, requisitos de calibración y resultados de las dos ejecuciones. El flujo de CPU separa admisión, reconstrucción y ajuste RGB. El visor autónomo permite girar el edificio, alternar la superficie y sus gaussianas y medir en la malla con dos toques. El control en 21,901 nodos se hizo sobre terreno sintético.

## Dos lotes, 200 entradas

`uv run --locked python n3d inventory` resume el inventario. La opción `--full` devuelve el detalle y la evidencia de cada entrada. La [tabla de referencias](reference-lock.csv) conserva revisión, ruta de licencia, SHA-256 y familia identificada en el archivo de cada proyecto. [El registro de decisiones](inventory.py) vincula las operaciones con código y resultados de pruebas. Revisa que existan sus referencias y no vuelve a ejecutar cada prueba.

| Estado | Número |
| --- | ---: |
| Proyectos con uso probado localmente | 119 |
| Pendientes | 7 |
| Reserva, incluidas alternativas de una función existente | 17 |
| Revisión de pesos o requisitos de IA | 18 |
| Excluidos de esta configuración | 6 |
| Entradas repetidas de la segunda lista | 33 |
| Total de entradas | 200 |

El recuento de 119 incluye bibliotecas, herramientas, pruebas, enlaces nativos y pesos. Es una medida de cobertura local. La certificación de producción sigue abierta. Dos lotes de 100 referencias se reducen a 167 proyectos únicos. El archivo de licencia de referencia puede cubrir solo un componente o una de varias opciones. Para versiones concretas de ejecución se debe consultar THIRD_PARTY.md y los archivos de bloqueo. No se han descargado modelos generativos ni autorizado excepciones comerciales.

## Límites y evidencia

La [prueba inicial](evidence/cpu.md) y el [informe de esta revisión](evidence/local.md) documentan alcance, mediciones y comandos. La operación en el teléfono cubre la edición del anteproyecto y el inventario local. Los cálculos de producción se ejecutan en el entorno de un agente. El sombreado por vértice, el terreno y la vegetación son aproximaciones. La plantilla de estudio admite un contorno ortogonal con terraza, frente de 16 a 30 m y fondo de 8 a 16 m. Las plantas son conceptuales. Se requieren más casos reales, revisión profesional y control de licencias transitivas antes de vender un plano técnico.

Quedan pendientes la validación de campo, las pruebas en un Android físico, el entrenamiento volumétrico completo, la generación de objetos completos desde fotos, el fotomontaje, la ejecución remota gestionada, la operación integral por MCP y las pruebas visuales contra fotos autorizadas. Las señales de profundidad son relativas. No se publica el estudio.

## Taller portátil, conjuntos y fichas

Las órdenes se ejecutan desde esta carpeta con las herramientas nativas y los activos documentados arriba. Para no desinstalar componentes de visión al cambiar de orden, usar el mismo grupo en cada paso.

```sh
npm ci --ignore-scripts
uv sync --locked --group vision
uv run --locked --group vision python n3d assets
uv run --locked --group vision python n3d studio
uv run --locked --group vision python n3d all patio.yaml
uv run --locked --group vision python n3d brief "Edificio en U de 23 x 12 m con 4 niveles" --project ejemplo-u --build
```

El taller genera `out/studio/Taller.html`. Edita frente, fondo, altura de entrepiso, niveles, terraza y cuatro plantas. Solo importa la geometría del edificio. Antes de importar se muestra un resumen para aprobar. El DXF móvil admite una polilínea ortogonal cerrada en la capa LOSA con unidades explícitas. El STL es un ensamblaje en milímetros. Se debe revisar antes de imprimir. El GLB está en metros. La lámina y las cotas de producción se obtienen con `n3d all` sobre el YAML guardado.

El MCP ya existente incorpora `verdugo_3d_preview`. Solo acepta un campo `request` de hasta 140 caracteres. Devuelve el bloque de edificio con dimensiones y forma sin ejecutar trabajos ni aceptar URL o rutas. El comando local `brief` utiliza la misma gramática restringida, genera una escena de prueba y lanza la cadena únicamente con `--build`. Cada identificador de proyecto debe ser nuevo.

### Prueba de conjunto y profundidad

```sh
uv run --locked --group vision python n3d depth-assets
uv run --locked --group vision python n3d estate out/private/site.json --project estudio-01
uv run --locked --group vision python n3d gen out/estudio-01/estate/coast.png --project relieve-01
```

Se lee un archivo privado de acuerdo con `Estate` en [estate.py](estate.py). Hay una entrada por identificador comercial. Los niveles repiten geometría y conservan los mismos identificadores. Los precios son enteros positivos en MXN o nulos. Un contacto opcional se usa para enlaces y QR sin enviar mensajes. Las coordenadas del ejemplo son locales y las cotas aproximadas se conservan como tales. El terreno es plano. El sol usa el sitio y la hora ilustrativos de la plantilla. Los solapes se notifican y la salida se marca como preliminar en todos los casos.

El archivo `panel.html` funciona por sí solo. La carpeta `instalable` necesita HTTPS o localhost para el service worker. No se comparte ni se publica automáticamente. Las ediciones del inventario se guardan en el navegador, con respaldo JSON y confirmación para restaurar. Solo la ficha de impresión del panel refleja de inmediato las ediciones. El PDF general refleja los datos de entrada del lote. Los archivos de proyecto incluyen datos comerciales. Mantenerlos fuera de Git.

El comando `gen` estima la profundidad relativa en CPU con el único peso bloqueado en [depth-lock.json](depth-lock.json). Exporta un mapa de 16 bits y un relieve GLB coloreado sin escala física. En un conjunto se muestrean rayos de la cámara para comparar el orden de profundidad contra el render. Esta prueba no mide las caras ocultas ni valida geometría real.

### Comprobaciones reproducibles

```sh
uv run --locked --group vision python -m unittest -v test_estate test_studio test_intake test_capture test_survey
node design/verify.mjs out/studio/Taller.html out/pruebas-taller
node estate/verify.mjs out/estudio-01/estate/panel.html out/estudio-01/estate out/pruebas-panel
node design/verify-offline.mjs out/estudio-01/estate/instalable out/cache.json
```

La prueba del panel usa una muestra privada con ocho módulos y mezcla conocida de estados. Prueba la primera ficha con un monto ficticio y borra los datos del navegador de prueba. Se puede pasar una carpeta de referencia como cuarto argumento para comparar `inicio.png`. Sin referencia, pixelmatch contrasta la página al abrirla y recargarla. Los resultados agregados están en [evidence/studio.json](evidence/studio.json). No incluye nombres, contactos ni copias del proyecto privado.

## Cadena de estudio con una escena privada

La [evidencia](evidence/chain.json) registra 110 referencias del flujo conjunto, incluidas las herramientas de instalación, validación y los enlaces utilizados para ejecutar bibliotecas nativas. Entre las 119 referencias con pruebas locales, 63 se incorporaron en esta revisión. Las otras nueve que se probaron por separado corresponden a captura y gaussianas, geodesia, conversión DWG, navegación por desplazamiento y Lighthouse. La [tabla de rutas](chain/registry.py) separa las 42 sin prueba de las seis excluidas y las 33 entradas repetidas. El campo de ruta futura solo describe los datos que necesita el trabajo pendiente. Los controles rechazan recuentos duplicados y evidencia ausente.

### Preparación del agente

Entorno Linux x86-64 con los requisitos del apartado de reproducción, GCC y G++ con C++17, libseccomp.so.2 y Chromium disponible en CHROME_PATH. Las dependencias y los recursos se preparan antes de leer el proyecto. Ejecutar desde la carpeta del paquete.

~~~sh
npm ci --ignore-scripts --no-fund --no-audit
uv sync --locked --group chain
.venv/bin/python n3d assets
.venv/bin/python n3d depth-assets
.venv/bin/python n3d chain-assets
.venv/bin/python n3d estate out/private/site.json --project estudio-02 --chain
.venv/bin/python n3d chain-check --project estudio-02
.venv/bin/python n3d chain-report --project estudio-02 > out/estudio-02/cobertura.html
.venv/bin/python n3d inventory --full
~~~

Si ya existe un resultado estate válido y aún no hay carpeta chain, ejecutar solamente la segunda parte con el identificador de ese proyecto.

~~~sh
.venv/bin/python n3d chain --project estudio-02
.venv/bin/python n3d chain-check --project estudio-02
.venv/bin/python n3d chain-report --project estudio-02 > out/estudio-02/cobertura.html
~~~

Cada ejecución conserva el estudio fuente. Se verifican su manifiesto, los archivos y las medidas. La cadena nueva se escribe en un directorio temporal y se mueve a su ubicación final después de los controles. Una versión existente se protege contra sobrescrituras. La carpeta chain contiene hashes SHA-256 de cada paso, las dependencias entre pasos y sus tiempos en manifest.json. El comando chain-check relee archivos y relaciones. Los hashes detectan modificaciones accidentales y no sustituyen una firma.

| Etapa | Resultado | Uso |
| --- | --- | --- |
| estate | master.step, master.glb, coast.png, conjunto.dxf, planta.pdf, fichas.pdf | Escena, render y libro de prueba |
| geometry y terrain | editable.glb, ground.glb, ground.mesh, inspection.vtp, labels.pmtiles | UV, tangentes, suelo en metros, malla refinada y etiquetas en píxeles locales |
| zones y bim | zones.ifc, zones.osm, spaces.frag, template-1-100.step | Envolvente interior bruta, zonas conceptuales y placa de prueba a escala |
| layout y light | layout.json, materials.mtlx, light.json | Comparables, colocación de asientos en cuadrícula, luz angular y materiales base |
| semantic | masks, mask-decoder.onnx | Segmentación guiada del render con SAM 2.1 Tiny y posprocesado sin pesos. Caché de características y entrada para edición, sin generación por difusión |
| exchange | mobile.glb, focus.json, tileset.json, relief.glb, condo-*.pdf | Modelo texturizado, ajuste de cámara, mosaico local, profundidad y fichas individuales |
| catalog y routes | review.pdf, units.json, alternative.json, review.ipynb | Datos de consulta, control de superficies, alternativa de volumen y cuaderno local |
| web, offline, contract y delivery | delivery/studio.html, mobile.json, quality.xml | Panel sin servidor, prueba móvil en Chromium, cinco controles de consistencia y copia verificada |

El archivo studio.html incorpora las seis descargas del estudio y los avisos de interfaz. La pestaña Detalle permite acercar la imagen y ocultar la silueta. La selección comercial usa identificadores del plano. El mapa emplea un origen arbitrario y carece de cartografía externa. El modelo editable mantiene su atlas de UV y tangentes. El modelo móvil tiene otra proyección para tres texturas repetibles. Los cambios comerciales permanecen en el almacenamiento local del navegador. Usar la copia de inventario para moverlos entre dispositivos. Las fichas estáticas del libro corresponden a los datos de entrada. Para imprimir las modificaciones usar la ficha del panel.

El proceso local de la cadena limita la creación de sockets a AF_UNIX antes de abrir el proyecto. Si el filtro no puede instalarse, el proceso se detiene. Tras detectar un intento de telemetría en la primera ejecución se retiró ONNX Runtime 1.32.0 y se fijó 1.22.1 con telemetría desactivada y el filtro heredado por los subprocesos. Los instaladores de recursos tienen acceso a descargas verificadas por separado. El navegador se comprueba además en modo desconectado. La prueba de Worker se limita a compilación local y consultas en memoria. El MCP devuelve un volumen conceptual derivado del módulo medio y no ejecuta tareas externas. Los metadatos de Kaggle quedan como borrador local.

La concordancia de máscaras se mide frente a una proyección aproximada de sólidos ordenados por distancia. La vegetación y las oclusiones pueden alterar el resultado. El estudio de apertura angular considera materiales opacos. La simulación de cajas se realiza sobre un plano ideal. El cálculo de la tira a escala es una prueba numérica con una solución conocida. Siguen sin medir la precisión de campo, la seguridad estructural, el desempeño térmico, la comparación fotográfica y la experiencia en un teléfono físico. Falta revisar las licencias transitivas y obtener la aprobación del cliente antes de publicar.
