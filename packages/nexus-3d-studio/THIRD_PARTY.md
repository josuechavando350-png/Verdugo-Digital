# Componentes utilizados en la prueba interna

Los dos inventarios describen candidatos. Los componentes directos de esta prueba se enumeran a continuación. Las versiones resueltas, los artefactos de instalación y sus huellas están en [uv.lock](uv.lock) y [package-lock.json](package-lock.json). No se descargan modelos generativos. Las cuentas, MCP, servicios externos y pesos de IA generativa permanecen fuera de esta prueba.

| Proyecto | Versión de referencia | Licencia del componente | Tipo y alcance |
|---|---|---|---|
| CPython | 3.12.16 | [PSF](https://github.com/python/cpython/blob/v3.12.16/LICENSE) | Intérprete local |
| uv | 0.13.13 | [MIT](https://github.com/astral-sh/uv/blob/0.13.13/LICENSE-MIT) | Entorno |
| Node.js | 24.24.0 | [MIT y avisos](https://github.com/nodejs/node/blob/v24.24.0/LICENSE) | Entorno |
| CadQuery | 2.7.0 | [Apache-2.0](https://github.com/CadQuery/cadquery/blob/v2.7.0/LICENSE) | Código CAD |
| cadquery-ocp | 7.8.1.1.post1 | [Apache-2.0](https://github.com/CadQuery/OCP/blob/7.8.1.1/LICENSE) | Enlace interno sin cambios |
| Open CASCADE | 7.8.1 | [LGPL 2.1](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/LICENSE_LGPL_21.txt) con [excepción](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/OCCT_LGPL_EXCEPTION.txt) | Biblioteca interna sin cambios |
| Pydantic | 2.13.4 | [MIT](https://github.com/pydantic/pydantic/blob/v2.13.4/LICENSE) | Validación |
| Typer | 0.20.0 | [MIT](https://github.com/fastapi/typer/blob/0.20.0/LICENSE) | CLI |
| NumPy | 2.3.5 | [BSD-3 y avisos](https://github.com/numpy/numpy/blob/v2.3.5/LICENSE.txt) | Geometría |
| pandas | 3.1.2 | [BSD-3](https://github.com/pandas-dev/pandas/blob/v3.1.2/LICENSE) | Índice de tiempo requerido por pvlib |
| pvlib-python | 0.13.1 | [BSD-3](https://github.com/pvlib/pvlib-python/blob/v0.13.1/LICENSE) | Posición solar |
| ezdxf | 1.4.5 | [MIT](https://github.com/mozman/ezdxf/blob/v1.4.5/LICENSE) | Dibujo |
| Matplotlib | 3.10.8 | [Matplotlib, estilo PSF](https://github.com/matplotlib/matplotlib/blob/v3.10.8/LICENSE/LICENSE) | Generación interna solicitada. Sin redistribución de la biblioteca |
| pypdfium2 | 5.13.0 | [BSD-3/Apache-2.0 y avisos PDFium](https://github.com/pypdfium2-team/pypdfium2/tree/5.13.0/LICENSES) | Lectura de control |
| python-qrcode | 8.2 | [BSD-3](https://github.com/lincolnloop/python-qrcode/blob/v8.2/LICENSE) | Solo con URL facilitada |
| Blender | 4.3.2 | [GPL, avisos de Debian](https://sources.debian.org/src/blender/4.3.2%2Bdfsg-2/debian/copyright/) | Solo CLI externo. No empaquetar |
| glTF-Blender-IO | 4.3.47 | [Apache-2.0](https://github.com/KhronosGroup/glTF-Blender-IO/blob/main/LICENSE.txt) | Importador de Blender integrado |
| Open Image Denoise | 2.3.3 | [Apache-2.0](https://github.com/RenderKit/oidn/blob/v2.3.3/LICENSE.txt) | CLI local. Filtro RT CPU integrado de esa distribución |
| Typst | 0.15.1 | [Apache-2.0](https://github.com/typst/typst/blob/v0.15.1/LICENSE) | CLI local |
| Three.js | 0.187.0 | [MIT](https://github.com/mrdoob/three.js/blob/r187/LICENSE) | Código entregado con su aviso |
| glTF Transform core, functions, extensions | 4.5.1 | [MIT](https://github.com/donmccurdy/glTF-Transform/blob/41156dfa2324ac6c44ddf0a40ec0da194c4731d6/LICENSE.md) | Procesado interno |
| meshoptimizer | 1.3.0 | [MIT](https://github.com/zeux/meshoptimizer/blob/v1.3/LICENSE.md) | Reordenación de vértices |
| glTF Validator | 2.0.0-dev.3.10 | [Apache-2.0](https://github.com/KhronosGroup/glTF-Validator/blob/2.0.0-dev.3.10/LICENSE) | Control local |
| Vite | 7.3.1 | [MIT y avisos](https://github.com/vitejs/vite/blob/v7.3.1/LICENSE) | Compilación |
| Playwright | 1.60.0 | [Apache-2.0](https://github.com/microsoft/playwright/blob/v1.60.0/LICENSE) | Prueba |
| Lighthouse | 13.0.1 | [Apache-2.0](https://github.com/GoogleChrome/lighthouse/blob/v13.0.1/LICENSE) | Prueba |
| IfcOpenShell Python | 0.9.0.post1 | [LGPL-3.0-or-later](https://pypi.org/project/ifcopenshell/0.9.0.post1/) · [texto](https://www.gnu.org/licenses/lgpl-3.0.html) | Biblioteca Python sin cambios. Licencia de la rueda en METADATA y cabecera de ifcopenshell/__init__.py. Se excluyen las otras aplicaciones del monorepositorio |
| Shapely | 2.2.0 | [BSD-3](https://github.com/shapely/shapely/blob/2.2.0/LICENSE.txt) | Código geométrico local |
| GEOS | 3.14.1 | [LGPL-2.1](https://github.com/libgeos/geos/blob/3.14.1/COPYING) | Biblioteca sin cambios incluida por Shapely, aviso LICENSE_GEOS |
| SciPy | 1.18.1 | [BSD-3 y avisos](https://github.com/scipy/scipy/blob/v1.18.1/LICENSE.txt) | Componentes conexos del escaneo |
| LibreDWG | 0.15 | [GPL-3.0](https://github.com/LibreDWG/libredwg/blob/0.15/COPYING) | Solo ejecutables externos dwg2dxf y dxf2dwg. El segundo es para pruebas |
| FFmpeg y ffprobe | 7.1.6-0+deb13u1 | [GPL-2.0+ y avisos de Debian](https://sources.debian.org/src/ffmpeg/7%3A7.1.6-0%2Bdeb13u1/debian/copyright/) | Solo CLI externo de Debian, incluye codificación mediante libx264. Ningún ejecutable en la salida |
| Basis Universal | c9891ef68870d5e9e46b4ba73a9d7be960e2a019 | [Apache-2.0](https://github.com/BinomialLLC/basis_universal/blob/c9891ef68870d5e9e46b4ba73a9d7be960e2a019/LICENSE) | Codificador WASM de KTX2 interno, fijado en encoder.json. El transcodificador web es el incluido en Three r187 |
| detect-gpu | 5.0.70 | [MIT](https://unpkg.com/detect-gpu@5.0.70/LICENSE) | Clasificación con datos locales |
| webgl-constants | 1.1.1 | [MIT](https://unpkg.com/webgl-constants@1.1.1/LICENSE) | Dependencia del visor |
| Lenis | 1.3.30 | [MIT](https://unpkg.com/lenis@1.3.30/LICENSE) | Control del recorrido |
| ktx-parse | 1.1.0 | [MIT](https://unpkg.com/ktx-parse@1.1.0/LICENSE) | Aviso de la biblioteca de lectura, vendorizada también por Three r187 |

Se descartó el paquete binario KTX-Software 4.4.2 tras identificar la [excepción para etcdec](https://github.com/KhronosGroup/KTX-Software/blob/v4.4.2/LICENSE.md). La versión final genera los mapas directamente con Basis Universal. No se distribuye ni se necesita el binario de Khronos. Los programas GPL se invocan en procesos separados. Los avisos de código del visor se conservan en NOTICES.txt y en el HTML autónomo.

El archivo de fuentes de LibreDWG 0.15 utilizado para compilar los dos ejecutables tiene SHA-256 `fa24ad4798fcb68ac3432bc6658f037a58d094bde764fa2ca32d86a25266b48d`. El código del estudio no lo empaqueta. Los únicos datos del escaneo utilizados son píxeles de entrada y una escala opcional. No se incorporó ningún modelo OCR.

Los 13 mapas e iluminación de Poly Haven son recursos [CC0](https://polyhaven.com/license) fijados por SHA-256 y URL directa en [assets.json](assets.json). Se almacenan fuera de Git. Solo los productos derivados se entregan con la demostración.

La prueba se ejecuta con herramientas de desarrollo locales. Las licencias especiales de Python y Matplotlib están identificadas por separado a petición del encargo. Queda pendiente auditar todas las dependencias transitivas y avisos antes de cualquier distribución comercial. Ninguna entrada da de alta un proveedor ni otorga una excepción en Verdugo.

## Levantamiento local y ajuste de color

En esta etapa se utilizó exclusivamente código y el video generado por el estudio. No se descargaron pesos de IA. Los nombres de paquete, versiones y hashes de distribución están en los archivos de bloqueo. Las licencias de las ruedas Python se leyeron en sus carpetas dist-info y los avisos de JavaScript en los paquetes npm. Las versiones de los repositorios de referencia pueden diferir de los artefactos instalados.

| Proyecto | Versión | Licencia o aviso | Uso |
| --- | --- | --- | --- |
| OpenCV | opencv-python-headless 5.1.0.95 | [Apache-2.0](https://github.com/opencv/opencv/blob/5.1.0/LICENSE) y [envoltorio MIT y avisos](https://pypi.org/project/opencv-python-headless/5.1.0.95/) | Fotogramas calibrados, flujo óptico y proyección |
| COLMAP | pycolmap 4.2.1 | [BSD-3](licenses/pycolmap-4.2.1-COPYING.txt) y COPYING.txt de la [rueda](https://pypi.org/project/pycolmap/4.2.1/) | Reconstrucción dispersa en CPU |
| Open3D | open3d-cpu 0.20.0 | [MIT](https://github.com/isl-org/Open3D/blob/v0.20.0/LICENSE) | Filtrado de puntos |
| gsplat | 1.5.3 | [Apache-2.0](https://github.com/nerfstudio-project/gsplat/blob/v1.5.3/LICENSE) | Proyección de gaussianas con implementación PyTorch en CPU |
| PyTorch | 2.14.1+cpu | [BSD y avisos](https://github.com/pytorch/pytorch/blob/v2.14.1/LICENSE) | Ajuste local de color con Adam. Rueda oficial solo CPU |
| trimesh | 5.2.5 | [MIT](https://github.com/mikedh/trimesh/blob/5.2.5/LICENSE.md) | Construcción y lectura GLB |
| Manifold | manifold3d 4.0.0 | [Apache-2.0](https://github.com/elalish/manifold/blob/v4.0.0/LICENSE) | Recorte de sólidos |
| Pint | 0.26.2 | [BSD-3](https://github.com/hgrecco/pint/blob/0.26.2/LICENSE) | Referencias en m, cm y mm |
| GDAL | 3.10.3 | [MIT y avisos](https://github.com/OSGeo/gdal/blob/v3.10.3/LICENSE.TXT) | CLI local de georreferencia y GeoTIFF |
| PROJ | 9.6.0 | [MIT y avisos](https://github.com/OSGeo/PROJ/blob/9.6.0/COPYING) | Reproyección a UTM de GDAL con biblioteca del sistema |
| PlayCanvas splat-transform | 3.13.1 | [MIT](https://unpkg.com/@playcanvas/splat-transform@3.13.1/LICENSE) | Conversión local PLY a SOG en CPU |
| Spark | 2.4.0 | [MIT](https://unpkg.com/@sparkjsdev/spark@2.4.0/LICENSE) | Vista de gaussianas. Aviso en HTML |
| three-mesh-bvh | 0.10.1 | [MIT](https://unpkg.com/three-mesh-bvh@0.10.1/LICENSE) | Intersección de rayos al medir. Aviso en HTML |
| nbformat | 5.11.1 | [BSD-3](https://github.com/jupyter/nbformat/blob/v5.11.1/LICENSE) | Generación y validación del cuaderno de inspección |

La rueda de PyTorch incluye además avisos Apache, BSD, BSL y MIT. Los programas Python y los componentes nativos del equipo de producción se mantienen fuera del visor. La verificación de los archivos de licencia de referencia no equivale a una auditoría de todas las bibliotecas enlazadas, patentes, matrices de pesos ni del producto distribuible. No se autorizó ningún servicio comercial nuevo.

## Taller, panel y estimación de profundidad

Los archivos de licencia de las distribuciones fijadas se leyeron localmente. Las páginas de npm identifican el archivo que se distribuye con cada paquete. El HTML incorpora avisos de los módulos que se entregan al navegador.

| Componente | Versión | Licencia o declaración | Uso |
| --- | --- | --- | --- |
| Earcut | 3.2.4 | [ISC](https://unpkg.com/earcut@3.2.4/LICENSE) | Código, triangular tapas en WebGL |
| Polylabel | 2.1.0 | [ISC](https://unpkg.com/polylabel@2.1.0/LICENSE) | Código, centrar rótulos en plantas cóncavas |
| tinyqueue | 3.0.0 | [ISC](https://unpkg.com/tinyqueue@3.0.0/LICENSE) | Dependencia de Polylabel |
| dxf-parser | 1.1.2 | [MIT](https://unpkg.com/dxf-parser@1.1.2/LICENSE) | Código, revisión DXF en el teléfono |
| loglevel | 1.9.2 | [MIT](https://unpkg.com/loglevel@1.9.2/LICENSE-MIT) | Dependencia del lector DXF |
| Preact | 10.29.8 | [MIT](https://unpkg.com/preact@10.29.8/LICENSE) | Código del panel local |
| Workbox precaching | 7.3.0 | [MIT](https://unpkg.com/workbox-precaching@7.3.0/LICENSE) | Código de caché. Core, routing y strategies de la misma versión |
| pixelmatch | 8.0.0 | [ISC](https://unpkg.com/pixelmatch@8.0.0/LICENSE) | Código de prueba visual |
| pngjs | 7.0.0 | [MIT](https://unpkg.com/pngjs@7.0.0/LICENSE) | Dependencia de pruebas de pixelmatch |
| Transformers | 4.57.3 | [Apache-2.0](https://github.com/huggingface/transformers/blob/v4.57.3/LICENSE) | Código para el estimador de profundidad |
| safetensors | 0.7.0 | [Apache-2.0](https://github.com/huggingface/safetensors/blob/v0.7.0/LICENSE) | Código, lectura de tensores |
| huggingface-hub | 0.36.0 | [Apache-2.0](https://github.com/huggingface/huggingface_hub/blob/v0.36.0/LICENSE) | Lectura local de ficha y descarga opcional fijada |
| Depth Anything V2 Small | 5426e4f0f36572d16453bbda7a8389317b1bef99 | [Apache-2.0 según la ficha del peso](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf/blob/5426e4f0f36572d16453bbda7a8389317b1bef99/README.md) y [licencia del proyecto](https://github.com/DepthAnything/Depth-Anything-V2/blob/a561b849ebae10a6f5ef49e26c83cbbcd36c71bf/LICENSE) | Pesos Small convertidos a safetensors. SHA-256 en depth-lock.json. Sin repositorio ejecutable remoto, sin otras variantes |

La compilación no redistribuye los pesos, el entorno Python ni los programas de escritorio. La validación de dependencias transitivas para distribuir el entorno completo sigue abierta. Los mapas de ejemplo usan los mismos recursos de Poly Haven ya fijados. Los datos del sitio y los teléfonos de ventas pertenecen a la entrada local privada y se excluyen del repositorio.
