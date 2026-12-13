# Nexus 3D Studio · rama 3D

Prueba de producción en CPU, separada del catálogo comercial y SQLite de Verdugo Digital, con una herramienta de previsualización en el MCP existente. La demostración base usa **Casa Marea**, un edificio ficticio de cuatro niveles. No contiene planos ni información de clientes. No despliega servicios, compra cómputo o activa cuentas.

## Taller de piezas y maqueta conectada

El [registro de la prueba](evidence/finish.json) distingue 137 orígenes usados por la cadena anterior y 24 componentes adicionales. En las dos listas hay otras 33 referencias duplicadas y seis excluidas. Para conocer la operación exacta de cada repositorio usa `n3d inventory --finish --full`. La consulta sin esta opción conserva el inventario histórico del visor. El recuento de componentes no acredita 161 modelos de IA ni una plataforma general de generación 3D.

La salida principal es `out/<proyecto>/finish/Taller-3D.html`. Se puede abrir en un navegador con WebGL 2 sin servidor. La pestaña Pieza crea sólidos de revolución a partir de una silueta. Ajusta altura, diámetro, estrías y material. Usa una foto frontal de una pieza sin asas con fondo uniforme o transparente. La muestra inicial se preparó en CPU con BiRefNet. La carga de una foto nueva en el teléfono usa contraste con el fondo y detección de bordes por filas. La boca y la base se cierran. La exportación DXF representa la sección exterior sin estrías, en milímetros.

**Colocar en las terrazas** incorpora copias del modelo a la geometría del jardín en memoria. Las copias conservan el tamaño real de la pieza. Revisa posibles cruces con muebles y vegetación. Abre el panel de Maqueta y guarda una copia portátil para conservar el jardín y las modificaciones de ventas. La copia es privada. El JSON de Pieza guarda los ajustes del editor. En Archivos se descargan los resultados originales del proceso de CPU.

### Ejecutar y comprobar

Se requieren las instalaciones de la cadena de estudio y del visor ampliado, Linux x86-64, Go 1.27.5, g++ con C++17, libtesseract.so.5 de Tesseract 5.5.0, FFmpeg con libx264 y Chromium. Configura CHROME_PATH si se utiliza un ejecutable local. La instalación de fuentes públicas se ejecuta antes de abrir la escena. La ejecución sobre el proyecto bloquea los sockets de red. El taller usa el perfil de Python `uv sync --locked --group chain` y las dependencias de `npm ci --ignore-scripts` ya instaladas.

~~~sh
.venv/bin/python n3d forge-assets
.venv/bin/python n3d estate out/private/site.json --project estudio-04 --demo-terrain --finish
.venv/bin/python n3d finish-check --project estudio-04
.venv/bin/python n3d inventory --finish
.venv/bin/python n3d finish-report > out/integraciones.html
~~~

En un proyecto que ya tenga una salida `plus` verificada, ejecutar únicamente `.venv/bin/python n3d finish --project estudio-03` y la verificación correspondiente. La salida se crea de forma atómica y se rechaza sobrescribir versiones. Para cambiar a una captura propia se sustituye `--demo-terrain` por `--capture` y el directorio de la captura calibrada. En modo plano se omiten las operaciones que dependen de la superficie levantada. El informe de inventario muestra el estudio de prueba documentado. Cada ejecución nueva tiene su propio comprobante y manifiesto.

La [bitácora del taller](evidence/finish.md) describe las pruebas y los límites. Las referencias a pesos pendientes del inventario histórico siguen aplicando a los modelos completos. El listado de [componentes y licencias](THIRD_PARTY.md) distingue estos modelos de las funciones parciales.

## Visor ampliado para estudios inmobiliarios

La [evidencia de la ampliación](evidence/plus.json) registra 137 orígenes distintos. Los 127 de la cadena base se verificaron otra vez a partir de sus manifiestos y archivos. Se ejecutaron diez integraciones adicionales sobre esas salidas, sin volver a renderizar la escena original. Faltan 24 proyectos. Esta cobertura incluye componentes concretos y pruebas. No acredita 137 programas completos en el teléfono, ni generación 3D general a partir de texto o fotos.

El visor se entrega en `out/<proyecto>/plus/studio.html`. Funciona en un navegador local con WebGL 2. El cálculo de la maqueta y la inferencia usan el equipo Linux del agente. El archivo contiene datos de prueba y contacto. Consérvalo privado hasta revisar los datos.

- **Recorrido** cambia la posición solar en tres fechas y 52 horarios. Muestra por nivel el tiempo medio de sol directo de nueve puntos a 1.1 m sobre la terraza, con dirección +Y supuesta como norte. Cristales y barandales se toman como transparentes. El cálculo omite terreno, plantas, clima, edificios vecinos y los cambios interactivos de las lamas.
- **Simular giro de celosías** utiliza una ley de ángulo impuesta a un sólido rígido en Chrono. Se estudian dos segundos a 240 Hz, con 121 muestras de posición a 60 Hz. La geometría proyectada frena en la última muestra anterior al primer cruce. Los siete paneles de cada grupo giran juntos. La madera de 570 kg/m³ es un supuesto. El ensayo conceptual omite mecanismos reales, deformaciones, tolerancias y viento.
- **IA** permite revisar un recorte de BiRefNet en dos fondos y descargar el PNG. Se conserva la imagen de profundidad. La máscara de primer plano necesita revisión manual.
- **Estudio 3D y descargas** añade el jardín conceptual y el archivo IDS. La herramienta de buildingSMART audita la estructura y el contenido de la especificación. El control local con IfcOpenShell exige por separado un nombre de espacio exacto por módulo y nivel. Con captura se añaden la nube LAS y el OBJ de cuadriláteros. Las palmeras son ambientación fuera del polígono.
- La nube se expresa en metros locales XYZ sin CRS. El formato LAS no indica una captura con LiDAR. La malla OBJ es una variante editable con Y hacia arriba. Sus bordes pueden diferir del GLB original, que permanece intacto.

### Reproducir la ampliación

Preparar el agente según el apartado de la cadena de estudio, con zstd, GCC, libgomp, bibliotecas del sistema Qt 5 y su complemento de plataforma offscreen. El instalador independiente verifica versiones y huellas antes de abrir un proyecto. Se requieren archivos públicos y un entorno Linux x86-64 con CPython 3.12.

~~~sh
.venv/bin/python n3d plus-assets
.venv/bin/python n3d estate out/private/site.json --project estudio-03 --demo-terrain --plus
.venv/bin/python n3d plus-check --project estudio-03
.venv/bin/python n3d chain-report --plus --project estudio-03 > out/estudio-03/cobertura.html
.venv/bin/python n3d chain-video --plus --project estudio-03
~~~

Para reanudar un proyecto que ya tenga `estate` y `chain` completos se usa `.venv/bin/python n3d plus --project estudio-02`. El comando verifica los manifiestos, los archivos y los datos de escena antes de partir del visor previo. Recompila la aplicación desde el código local. La versión anterior permanece intacta. Se detiene si ya existe una ampliación. Para solo plano se omiten LAS y retopología. El video automatizado se limita al caso de terreno sintético.

Las pruebas bloquean conexiones de red en los procesos locales, comparan las descargas byte a byte, ejercitan controles, verifican el cambio de imagen del lienzo, editan precio y estado, y abren el HTML actualizado en un contexto limpio. Los resultados móviles corresponden a Chromium simulado. Pendientes de campo, revisión de obra y licencia comercial detallada en [evidencia y límites](evidence/plus.md).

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

## Inventario histórico del visor ampliado, antes del taller

`uv run --locked python n3d inventory` resume el inventario. La opción `--full` devuelve el detalle y la evidencia de cada entrada. La [tabla de referencias](reference-lock.csv) conserva revisión, ruta de licencia, SHA-256 y familia identificada en el archivo de cada proyecto. [El registro de decisiones](inventory.py) vincula las operaciones con código y resultados de pruebas. Revisa que existan sus referencias y no vuelve a ejecutar cada prueba.

| Estado | Número |
| --- | ---: |
| Proyectos con uso probado localmente | 137 |
| Reserva, incluidas alternativas de una función existente | 7 |
| Revisión de pesos o requisitos de IA | 17 |
| Excluidos de esta configuración | 6 |
| Entradas repetidas de la segunda lista | 33 |
| Total de entradas | 200 |

El recuento de 137 incluye bibliotecas, herramientas, pruebas, enlaces nativos y pesos. Es una medida de cobertura local. La certificación de producción sigue abierta. Dos lotes de 100 referencias se reducen a 167 proyectos únicos. El archivo de licencia de referencia puede cubrir solo un componente o una de varias opciones. Para versiones concretas de ejecución se debe consultar THIRD_PARTY.md y los archivos de bloqueo. No se han descargado modelos generativos ni autorizado excepciones comerciales.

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

La [prueba base](evidence/chain.json) cubre 127 de los 161 orígenes candidatos. El recuento incluye bibliotecas, pesos, preparación del entorno, programas y herramientas de validación usados en 22 etapas, incluida la generación inicial del conjunto. No equivale a 127 modelos de IA. Los nueve componentes que requerían ensayos separados ya participan en esta ruta. Se incorporaron ocho operaciones de otros proyectos del catálogo, con el alcance indicado en [el inventario](chain/registry.py). Hay 34 orígenes sin prueba integrada. Las seis exclusiones y las 33 repeticiones se contabilizan aparte.

El [orden de etapas](chain/graph.py) indica qué resultados consume cada operación. Cada etapa comprueba la integridad de las salidas anteriores y entrega archivos que se registran una sola vez. La edición de un precio en el visor actualiza el inventario y las vistas actuales. Para incorporar cambios a los archivos técnicos originales o modificar medidas se genera otra versión desde el JSON exportado. Las ediciones locales no se sincronizan entre vendedores.

### Preparación del agente

Entorno Linux x86-64 con los requisitos del apartado de reproducción, GCC y G++ con C++20, Node 24, LibreDWG 0.15, GDAL, Blender 4.3.2 con OpenVDB, libseccomp.so.2 y Chromium disponible en CHROME_PATH. Las dependencias y los recursos se preparan antes de leer el proyecto. Ejecutar desde la carpeta del paquete.

~~~sh
npm ci --ignore-scripts --no-fund --no-audit
uv sync --locked --group chain
.venv/bin/python n3d assets
.venv/bin/python n3d depth-assets
.venv/bin/python n3d chain-assets
.venv/bin/python n3d estate out/private/site.json --project estudio-02 --chain --demo-terrain
.venv/bin/python n3d chain-check --project estudio-02
.venv/bin/python n3d chain-report --project estudio-02 > out/estudio-02/cobertura.html
.venv/bin/python n3d inventory --full
~~~

Si ya existe un resultado estate válido y aún no hay carpeta chain, ejecutar solamente la segunda parte con el identificador de ese proyecto.

~~~sh
.venv/bin/python n3d chain --project estudio-02 --demo-terrain
.venv/bin/python n3d chain-check --project estudio-02
.venv/bin/python n3d chain-report --project estudio-02 > out/estudio-02/cobertura.html
~~~

### Elegir los datos del terreno

La opción `--demo-terrain` genera 120 segundos de video sintético con controles trasladados al centro del predio. Es una prueba de software con una referencia cartográfica de ejemplo. No representa un levantamiento de la propiedad. La toma temporal se elimina al cerrar el proceso. El comando `.venv/bin/python n3d chain-video --project estudio-02` abre la entrega ya verificada, graba el flujo móvil de prueba con un precio ficticio y guarda un MP4 privado y sus hashes en la carpeta demostracion. Se requiere una prueba sintética con al menos dos unidades.

Para usar material propio, sustituir `--demo-terrain` por `--capture out/private/levantamiento`. La carpeta local incluye los siguientes archivos.

- `video.mp4` con una toma de al menos 120 segundos y vistas solapadas.
- `control.json` según [Calibration](survey.py), con `synthetic` en falso, SHA-256 del video, dimensiones, focal, unidades, al menos tres puntos no colineales de ajuste y uno de control independiente. Las vistas se numeran de 0 a 39 cada tres segundos. Las coordenadas deben referirse al origen y ejes del plano y la altura de referencia debe ser local.
- `origin.json` con latitud y longitud numéricas en `lat` y `lon`, y `axes` igual a `east-north`. Solo usar si X apunta al este e Y al norte de la cuadrícula proyectada. Si no se cuenta con esa alineación todavía, conservar la modalidad sin captura.

Sin ninguna de las dos opciones se omite el procesamiento de captura. La cadena de plano usa 117 orígenes y siete descargas. La tabla de estado usa la evidencia de la modalidad seleccionada. El uso de una grabación propia nunca marca una validación de campo automática.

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
| plot | huellas.dwg, plot.json | Contornos en metros importados de vuelta. El DXF conserva las anotaciones |
| survey y fit | terreno.glb, relieve.tif, color.sog, metrics.json | Reconstrucción y color de las muestras con validación en cinco vistas reservadas |
| miniature | maqueta-1-200.stl, miniature.blend, shell.json | Maqueta de volúmenes en milímetros, malla cerrada y coordenadas del terreno si hay captura |
| inspect y walk | recorrido.glb, camera.json, walk.json, parches.png | Pistas de cámara de Blender, materiales, pendientes y ventanas de ortofoto por ficha |
| web, offline, performance, contract y delivery | delivery/studio.html, mobile.json, performance.json, quality.xml | Visor, prueba móvil en Chromium, Lighthouse, nueve controles y copia local verificada |

El archivo studio.html contiene los avisos de interfaz y nueve descargas en la modalidad con terreno. En Recorrido, el desplazamiento sigue las poses leídas del GLB. En Terreno, ocultar el edificio permite ver la malla o la nube de color. La plataforma se eleva solo para exhibir el edificio y la línea de contorno. Las pendientes son promedios por área de triángulos en ventanas locales. Los valores de corte y relleno se calculan aparte a cota cero dentro del perímetro. La prueba de color evalúa RGB antes de comprimir y conserva fijas la posición y la forma de cada muestra.

En Panel local se puede guardar una nueva copia HTML que lleva incorporados los precios y estatus, además del contacto y la maqueta completa. El respaldo de inventario original se mantiene disponible. Los archivos privados se abren de forma local y nunca se incorporan al código de la rama. La prueba de copia usa un contexto sin datos de navegador compartidos.

La medición de Lighthouse usa el HTML real servido por memoria sobre el canal de DevTools, sin puerto HTTP, ni limitación de velocidad de red. Es una medición de laboratorio en Chromium. El DWG R2000 de contornos produjo avisos de estilo y referencias internas en LibreDWG. Se verificaron los 21 anillos cerrados, sus capas, coordenadas y unidades al reimportarlo. La compatibilidad con el software del cliente y la fabricación física quedan por confirmar.

El proceso local de la cadena limita la creación de sockets a AF_UNIX antes de abrir el proyecto. Si el filtro no puede instalarse, el proceso se detiene. Tras detectar un intento de telemetría en la primera ejecución se retiró ONNX Runtime 1.32.0 y se fijó 1.22.1 con telemetría desactivada y el filtro heredado por los subprocesos. Los instaladores de recursos tienen acceso a descargas verificadas por separado. El navegador se comprueba además en modo desconectado. La prueba de Worker se limita a compilación local y consultas en memoria. El MCP devuelve un volumen conceptual derivado del módulo medio y no ejecuta tareas externas. Los metadatos de Kaggle quedan como borrador local.

La concordancia de máscaras se mide frente a una proyección aproximada de sólidos ordenados por distancia. La vegetación y las oclusiones pueden alterar el resultado. El estudio de apertura angular considera materiales opacos. La simulación de cajas se realiza sobre un plano ideal. El cálculo de la tira a escala es una prueba numérica con una solución conocida. Siguen sin medir la precisión de campo, la seguridad estructural, el desempeño térmico, la comparación fotográfica y la experiencia en un teléfono físico. Falta revisar las licencias transitivas y obtener la aprobación del cliente antes de publicar.
