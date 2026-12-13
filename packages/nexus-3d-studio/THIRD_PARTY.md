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
| LibreDWG | 0.15 | [GPL-3.0](https://github.com/LibreDWG/libredwg/blob/0.15/COPYING) | Solo ejecutables externos dwg2dxf y dxf2dwg. Intercambio de contornos en R2000 y control de retorno |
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

## Cadena de estudio ampliada

Perfil de ejecución local para Linux. Los artefactos exactos se fijan en uv.lock, package-lock.json y chain/assets.json. Las distribuciones de Python incluyen paquetes de enlace y herramientas de soporte. La referencia de GitHub del catálogo y la versión instalada se revisan por separado. Falta la auditoría de dependencias transitivas para una redistribución comercial.

| Componente | Versión | Licencia revisada | Alcance |
| --- | --- | --- | --- |
| [fonttools](https://pypi.org/project/fonttools/4.69.1/#files) | 4.69.1 | [MIT](licenses/chain.md#fonttools) | Código local |
| [OpenImageIO](https://pypi.org/project/OpenImageIO/3.2.3.0/#files) | 3.2.3.0 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [opencolorio](https://pypi.org/project/opencolorio/2.6.0/#files) | 2.6.0 | [BSD y avisos](licenses/chain.md#opencolorio) | Código local |
| [openexr](https://pypi.org/project/openexr/3.5.5/#files) | 3.5.5 | [BSD y avisos](licenses/chain.md#openexr) | Código local |
| [materialx](https://pypi.org/project/materialx/1.39.6/#files) | 1.39.6 | [Apache-2.0](licenses/chain.md#materialx) | Código local |
| [scikit-image](https://pypi.org/project/scikit-image/0.26.0/#files) | 0.26.0 | [BSD y avisos](licenses/chain.md#scikit-image) | Código local |
| [pyvista](https://pypi.org/project/pyvista/0.49.3/#files) | 0.49.3 | [MIT](licenses/chain.md#pyvista) | Código local |
| [vtracer](https://pypi.org/project/vtracer/1.0.0/#files) | 1.0.0 | [MIT](https://github.com/visioncortex/vtracer/blob/1.0.0/LICENSE) | Código local |
| [svgelements](https://pypi.org/project/svgelements/1.9.6/#files) | 1.9.6 | [MIT](licenses/chain.md#svgelements) | Código local |
| [mapbox-earcut](https://pypi.org/project/mapbox-earcut/2.1.0/#files) | 2.1.0 | [ISC](licenses/chain.md#mapbox-earcut) | Código local |
| [pdfplumber](https://pypi.org/project/pdfplumber/0.11.7/#files) | 0.11.7 | [MIT](licenses/chain.md#pdfplumber) | Código local |
| [pytest](https://pypi.org/project/pytest/9.2.0/#files) | 9.2.0 | [MIT](licenses/chain.md#pytest) | Código local |
| [fastapi](https://pypi.org/project/fastapi/0.123.5/#files) | 0.123.5 | [MIT](licenses/chain.md#fastapi) | Código local |
| [accelerate](https://pypi.org/project/accelerate/1.16.0/#files) | 1.16.0 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [faiss-cpu](https://pypi.org/project/faiss-cpu/1.16.1/#files) | 1.16.1 | [MIT](licenses/chain.md#faiss-cpu) | Código local |
| [ortools](https://pypi.org/project/ortools/9.15.6755/#files) | 9.15.6755 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [kornia](https://pypi.org/project/kornia/0.8.2/#files) | 0.8.2 | [Apache-2.0](licenses/chain.md#materialx) | Código local |
| [mujoco](https://pypi.org/project/mujoco/3.3.7/#files) | 3.3.7 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [mitsuba](https://pypi.org/project/mitsuba/3.9.1/#files) | 3.9.1 | [BSD y avisos](licenses/chain.md#mitsuba) | Código local |
| [drjit](https://pypi.org/project/drjit/1.5.0/#files) | 1.5.0 | [BSD y avisos](licenses/chain.md#drjit) | Código local |
| [build123d](https://pypi.org/project/build123d/0.9.1/#files) | 0.9.1 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [PyNiteFEA](https://pypi.org/project/PyNiteFEA/1.6.2/#files) | 1.6.2 | [MIT](licenses/chain.md#pynitefea) | Código local |
| [pip](https://pypi.org/project/pip/24.3.1/#files) | 24.3.1 | [MIT](licenses/chain.md#pip) | Código local |
| [pyceres](https://pypi.org/project/pyceres/2.6/#files) | 2.6 | [Apache-2.0](licenses/chain.md#pyceres) | Código local |
| [onnx](https://pypi.org/project/onnx/1.23.2/#files) | 1.23.2 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [bitsandbytes](https://pypi.org/project/bitsandbytes/0.51.0/#files) | 0.51.0 | [MIT](licenses/chain.md#faiss-cpu) | Código local |
| [diffusers](https://pypi.org/project/diffusers/0.35.2/#files) | 0.35.2 | [Apache-2.0](licenses/chain.md#openimageio) | Código local |
| [pmtiles](https://pypi.org/project/pmtiles/3.8.2/#files) | 3.8.2 | [BSD y avisos](https://github.com/protomaps/PMTiles/blob/2a924423ca7db9a17157e5b17cb50437ac2c5f62/LICENSE) | Código local |
| [onnxruntime](https://pypi.org/project/onnxruntime/1.22.1/#files) | 1.22.1 | [MIT](licenses/chain.md#onnxruntime) | Código local |
| [mfem](https://pypi.org/project/mfem/4.8.0.1/#files) | 4.8.0.1 | [BSD y avisos](licenses/chain.md#mfem) | Código local |
| [embreex](https://pypi.org/project/embreex/4.4.0.post1/#files) | 4.4.0.post1 | [BSD y avisos](licenses/chain.md#embreex) | Código local |
| [colour-science](https://pypi.org/project/colour-science/0.4.7/#files) | 0.4.7 | [BSD y avisos](licenses/chain.md#colour-science) | Código local |
| [ipctk](https://pypi.org/project/ipctk/1.6.1/#files) | 1.6.1 | [MIT](licenses/chain.md#ipctk) | Código local |
| [kaggle](https://pypi.org/project/kaggle/1.7.4.5/#files) | 1.7.4.5 | [Apache-2.0](licenses/chain.md#kaggle) | Código SDK local, sin envío |
| [openstudio](https://pypi.org/project/openstudio/3.11.0/#files) | 3.11.0 | [BSD y avisos](https://github.com/NatLabRockies/OpenStudio/blob/v3.11.0/LICENSE.md) | Código local |
| @dimforge/rapier3d-compat | 0.21.0 | [Apache-2.0](https://unpkg.com/@dimforge/rapier3d-compat@0.21.0/LICENSE) | Código |
| @kitware/vtk.js | 38.2.19 | [BSD-3-Clause](https://unpkg.com/@kitware/vtk.js@38.2.19/LICENSE) | Código |
| @modelcontextprotocol/sdk | 1.32.2 | [MIT](https://unpkg.com/@modelcontextprotocol/sdk@1.32.2/LICENSE) | Código |
| @thatopen/components | 3.6.1 | [MIT](https://github.com/ThatOpen/engine_components/blob/7888ed9a9f260a6a9c6f6417e00368672cfa140d/LICENSE.md) | Código |
| @thatopen/fragments | 3.6.2 | [MIT](https://github.com/ThatOpen/engine_fragment/blob/7d2983d7f406f212965e20188c34fa8cddcf92db/LICENSE.md) | Código |
| 3d-tiles-tools | 0.5.0 | [Apache-2.0](https://unpkg.com/3d-tiles-tools@0.5.0/LICENSE.md) | Código |
| 3d-tiles-validator | 0.6.1 | [Apache-2.0](https://unpkg.com/3d-tiles-validator@0.6.1/LICENSE.md) | Código |
| cesium | 1.134.1 | [Apache-2.0](https://unpkg.com/cesium@1.134.1/LICENSE.md) | Código |
| draco3d | 1.5.9 | [Apache-2.0](https://github.com/google/draco/blob/1.5.9/LICENSE) | Código |
| hono | 5.0.2 | [MIT](https://unpkg.com/hono@5.0.2/LICENSE) | Código |
| howler | 2.2.4 | [MIT](https://unpkg.com/howler@2.2.4/LICENSE.md) | Código |
| jolt-physics | 1.1.2 | [MIT](https://unpkg.com/jolt-physics@1.1.2/LICENSE) | Código |
| lil-gui | 0.21.0 | [MIT](https://unpkg.com/lil-gui@0.21.0/LICENSE.md) | Código |
| maplibre-gl | 6.22.0 | [BSD-3-Clause](https://unpkg.com/maplibre-gl@6.22.0/LICENSE.txt) | Código |
| openseadragon | 6.1.1 | [BSD-3-Clause](https://unpkg.com/openseadragon@6.1.1/LICENSE.txt) | Código |
| pdf-lib | 1.17.1 | [MIT](https://unpkg.com/pdf-lib@1.17.1/LICENSE.md) | Código |
| pdfjs-dist | 4.10.38 | [Apache-2.0](https://unpkg.com/pdfjs-dist@4.10.38/LICENSE) | Código |
| postprocessing | 6.39.6 | [Zlib](https://unpkg.com/postprocessing@6.39.6/LICENSE.md) | Código |
| replicad | 1.2.2 | [MIT](https://unpkg.com/replicad@1.2.2/LICENSE) | Código |
| replicad-opencascadejs | 1.2.1 | [LGPL-2.1-only](https://unpkg.com/replicad-opencascadejs@1.2.1/LICENSE) | Biblioteca sin modificaciones |
| svgo | 4.1.0 | [MIT](https://unpkg.com/svgo@4.1.0/LICENSE) | Código |
| three-gpu-pathtracer | 0.0.31 | [MIT](https://unpkg.com/three-gpu-pathtracer@0.0.31/LICENSE) | Código |
| troika-three-text | 0.54.0 | [MIT](https://unpkg.com/troika-three-text@0.54.0/LICENSE) | Código |
| web-ifc | 0.0.81 | [MPL-2.0](https://unpkg.com/web-ifc@0.0.81/LICENSE.md) | Biblioteca sin modificaciones |
| wrangler | 4.57.0 | [Apache-2.0](https://github.com/cloudflare/workers-sdk/blob/wrangler@4.57.0/LICENSE-APACHE) | Código |
| sharp | 0.35.6 | [Apache-2.0](https://unpkg.com/sharp@0.35.6/LICENSE) | Código |
| jpcy/xatlas | f700c7790aaa | [MIT](https://github.com/jpcy/xatlas/blob/f700c7790aaa030e794b52ba7791a05c085faf0c/LICENSE) | Biblioteca interna |
| mmikk/MikkTSpace | 3e895b49d05e | [Zlib](https://github.com/mmikk/MikkTSpace/blob/3e895b49d05ea07e4c2133156cfa94369e19e409/mikktspace.h) | Biblioteca interna |
| AngusJohnson/Clipper2 | 4be4655694d7 | [BSL-1.0](https://github.com/AngusJohnson/Clipper2/blob/4be4655694d7e15e76ac6bfe9024fa534eed3428/LICENSE) | Biblioteca interna |
| AcademySoftwareFoundation/OpenPBR | 51b14a8afa42 | [Apache-2.0](https://github.com/AcademySoftwareFoundation/OpenPBR/blob/51b14a8afa42441881254d22a5fe807a95f35591/LICENSE) | Definición de materiales |
| facebookresearch/sam2 | 2b90b9f5ceec | [Apache-2.0](https://github.com/facebookresearch/sam2/blob/2b90b9f5ceec907a1c18123530e92e794ad901a4/LICENSE) | Referencia del modelo, ejecución mediante Transformers |
| facebook/sam2.1-hiera-tiny | de431c404385 | [Apache-2.0](https://huggingface.co/facebook/sam2.1-hiera-tiny/blob/de431c4043854a71d8101e17995dfe596bf101a5/README.md) | Pesos para segmentación estática |
| rclone | 1.70.2 | [MIT](https://github.com/rclone/rclone/blob/v1.70.2/COPYING) | CLI separado, solo copia local |

La conversión STEP de la plantilla usa un paquete WASM de OCCT, sin alterar ni incluir en el HTML. El panel incluye avisos de sus módulos de interfaz. La fuente numérica se genera con trazos propios. Wrangler solo compila en seco. Las pruebas emplean CPU y un navegador sin conexión. La configuración de SAM procede de la variante de video y se carga con la clase de imagen. Se rechazan claves faltantes y dimensiones incompatibles. No se probó el seguimiento de video.

## Conjunto, terreno y recorrido

La [lista de archivos](chain/addons.json) fija la revisión y el SHA-256 de las descargas y de cada licencia. Los programas externos trabajan en el agente. La entrega HTML incorpora los avisos de las dependencias de interfaz. Los siguientes usos corresponden a código o bibliotecas, sin pesos adicionales.

| Fuente | Versión | Licencia | Uso en la ejecución |
| --- | --- | --- | --- |
| OpenVDB | 10.0.1 del sistema, ABI 10.0 de Blender | [MPL-2.0](https://github.com/AcademySoftwareFoundation/openvdb/blob/v10.0.1/LICENSE) | Biblioteca sin modificar para consolidar volúmenes dentro de Blender |
| Eigen | 5.0.1 incluido en PMP | [MPL-2.0](https://github.com/pmp-library/pmp-library/blob/1c0820b19bfbd6eb1e92859f5194e477e044c848/external/eigen-5.0.1/COPYING.MPL2) | Cabeceras sin modificar con EIGEN_MPL2_ONLY |
| texture-synthesis | 0.8.2 | [Apache-2.0](https://github.com/EmbarkStudios/texture-synthesis/blob/0.8.2/LICENSE-APACHE) | CLI de síntesis de arena en mosaico con textura CC0 |
| puppeteer-core de Lighthouse | 24.43.1 | [Apache-2.0](https://github.com/puppeteer/puppeteer/blob/puppeteer-core-v24.43.1/LICENSE) | Transporte de DevTools por tubería local, sin servidor |
| BrunoLevy/geogram | c8f827f0d43fb9ee185a0e1013272b2ad1ed67db | [BSD-3-Clause](https://github.com/BrunoLevy/geogram/blob/c8f827f0d43fb9ee185a0e1013272b2ad1ed67db/LICENSE) | Normales de caras y ángulos locales de inclinación |
| pmp-library/pmp-library | 1c0820b19bfbd6eb1e92859f5194e477e044c848 | [MIT](https://github.com/pmp-library/pmp-library/blob/1c0820b19bfbd6eb1e92859f5194e477e044c848/LICENSE.txt) | Inspección de continuidad mediante semiaristas |
| playcanvas/supersplat | ad944eb8aca6eb0eff8c8e9f0e1848b269761b13 | [MIT](https://github.com/playcanvas/supersplat/blob/ad944eb8aca6eb0eff8c8e9f0e1848b269761b13/LICENSE) | Módulo de histogramas de las alturas de las gaussianas |
| domlysz/BlenderGIS | 2add45ffec547f419cc77563a7fe976fd6c8f0c4 | [GPL-3.0](https://github.com/domlysz/BlenderGIS/blob/2add45ffec547f419cc77563a7fe976fd6c8f0c4/LICENSE) | GeoScene se ejecuta únicamente dentro del proceso separado de Blender. Descargas de ImageIO deshabilitadas |
| nmoehrle/mvs-texturing | f3374298ac959cb5afe47a14e4d35d2ac7fbdbb1 | [BSD-3-Clause](https://github.com/nmoehrle/mvs-texturing/blob/f3374298ac959cb5afe47a14e4d35d2ac7fbdbb1/LICENSE.txt) | Empaquetado de parches de ortofoto mediante RectangularBin |
| KhronosGroup/glTF-Sample-Viewer | ff8138a7fde653099082a85ec1fb2044e0e3fe52 | [Apache-2.0](https://github.com/KhronosGroup/glTF-Sample-Viewer/blob/ff8138a7fde653099082a85ec1fb2044e0e3fe52/LICENSE.md) | Consulta del árbol de escena y nombres de propiedades de materiales |

La versión de OpenVDB cargada desde el sistema usa la licencia MPL-2.0, distinta de la revisión de catálogo. El archivo LICENSE de v10.0.1 tiene SHA-256 1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5. Los hashes de la versión ejecutable de texture-synthesis y del archivo de distribución constan en [el instalador](chain/addons.py). El visor aplica el recurso generado a la costa conceptual. La textura no representa el sitio levantado.

## Ampliación local de la cadena

Las referencias de ejecución están fijadas por URL y SHA-256 en [plus/lock.json](plus/lock.json). El perfil utiliza componentes específicos del catálogo. Los binarios, el código descargado y los pesos de trabajo quedan en el agente. Se conservan los archivos de licencia junto a las herramientas. La identificación de licencias directas no sustituye la revisión de todas las dependencias y condiciones para redistribuir.

| ID | Origen y versión | Componente ejecutado | Licencia consultada |
|---:|---|---|---|
| 10 | facebookresearch/pytorch3d 590f1630a5c8 | Transformaciones diferenciables de cámara | [BSD](https://raw.githubusercontent.com/facebookresearch/pytorch3d/590f1630a5c83e053d7f34af2b2c0b4cb3794282/LICENSE) |
| 34 | NVIDIA/warp b23ce6a75ef9 | Intersección rayo y triángulo en cabeceras C++, solo CPU | [Apache-2.0](https://raw.githubusercontent.com/NVIDIA/warp/b23ce6a75ef9bd67f3aa95f1c259fbcc3e3ccfd8/LICENSE.md) |
| 35 | guillaumeblanc/ozz-animation 744eb9d99f60 | Interpolación de vectores y cuaterniones | [MIT](https://raw.githubusercontent.com/guillaumeblanc/ozz-animation/744eb9d99f606eda849acb0b1204f7a3dc20bca1/LICENSE.md) |
| 55 | buildingSMART/IDS-Audit-tool 4aee20d55cc3 | ids-tool.CommandLine 1.0.125 e ids-lib 1.0.124 | [MIT](https://raw.githubusercontent.com/buildingSMART/IDS-Audit-tool/4aee20d55cc329d785bf2c21abb2707902ff1a3d/LICENSE) |
| 74 | PDAL/PDAL 7a7f3e3b31fd | LeExtractor para lectura binaria de LAS 1.2 | [BSD](https://raw.githubusercontent.com/PDAL/PDAL/7a7f3e3b31fd042e24e8648705346bd4e1ad6416/LICENSE.txt) |
| 75 | potree/potree b58a590ed6f1 | LASExporter con la ruta de Three.js adaptada | [BSD](https://raw.githubusercontent.com/potree/potree/b58a590ed6f1d2d19378f381149539b57f88416f/LICENSE) |
| 93 | projectchrono/chrono 10.0.0 | Chrono y PyChrono para el movimiento angular | [BSD](https://raw.githubusercontent.com/projectchrono/chrono/10.0.0/LICENSE) |
| 134 | huxingyi/autoremesher 1.2.0 | Ejecutable independiente de Linux | [MIT](https://raw.githubusercontent.com/huxingyi/autoremesher/1.2.0/LICENSE) |
| 137 | princeton-vl/infinigen 3a33ea7191a9 | Funciones de Beining Han para curvatura y separación de hojas, sin bpy | [BSD](https://raw.githubusercontent.com/princeton-vl/infinigen/3a33ea7191a9cece395eb572ee6136643b3c2a80/LICENSE) |
| 149 | ZhengPeng7/BiRefNet 7982911c8eaf | Código de referencia de BiRefNet | [MIT](https://raw.githubusercontent.com/ZhengPeng7/BiRefNet/7982911c8eaf343995f73bf7d73f48a9a0e4fef6/LICENSE) |

BiRefNet se ejecuta con el código de inferencia y los [pesos de la ficha MIT](https://huggingface.co/ZhengPeng7/BiRefNet/blob/e2bf8e4460fc8fa32bba5ea4d94b3233d367b0e4/README.md) en el mismo commit fijado de Hugging Face. La clase local revisada recibe los 754 tensores de un solo archivo safetensors verificado con carga estricta. No se usa resolución dinámica de código remoto ni pesos adicionales de backbone.

El perfil incluye las dependencias de ejecución timm 1.0.32 (Apache-2.0), einops 0.8.2 (MIT), torchvision 0.29.1+cpu (BSD-3-Clause) y .NET Runtime 8.0.34 (MIT). Los archivos LICENSE exactos se verifican dentro de [cada distribución fijada](plus/lock.json). El runtime de .NET incluye ThirdPartyNotices.txt. PyChrono y Chrono proceden de conda-forge para CPython 3.12. Se extraen únicamente las bibliotecas requeridas sin los datos y escenas de ejemplo.

AutoRemesher se ejecuta como CLI independiente con sus bibliotecas Qt 5 e ICU sin modificar. El complemento offscreen lo aporta el sistema. El uso de Warp se limita a la ruta de intersección nativa de CPU. Se excluye el paquete de aceleración CUDA. No se incluye ninguno de estos motores ni sus binarios en la descarga del visor.

## Componentes del taller de objetos

El [registro del taller](forge/lock.json) fija cada descarga por SHA-256. Los 24 componentes se contabilizan por separado de la base. Las operaciones de inferencia conservan la instalación de BiRefNet de la etapa anterior. No se descargan pesos nuevos. Los archivos de configuración de terceros se interpretan con una lista explícita de funciones y se ignoran sus rutas de modelos. Las descargas de código y los binarios de compilación permanecen en el agente.

| ID | Fuente y revisión | Código o datos utilizados | Licencia de referencia |
| --- | --- | --- | --- |
| 1 | black-forest-labs/flux2 50fe51627778 | Preparar el RGB para análisis. Sin síntesis de imágenes con FLUX. | [Apache-2.0](https://raw.githubusercontent.com/black-forest-labs/flux2/50fe5162777813d869182b139e83b10743caef15/LICENSE.md) |
| 4 | facebookresearch/dinov2 7764ea0f912e | Votar por vecinos entre colores LAB. Sin el codificador DINOv2. | [Apache-2.0](https://raw.githubusercontent.com/facebookresearch/dinov2/7764ea0f912e53c92e82eb78a2a1631e92725fc8/LICENSE) |
| 5 | ByteDance-Seed/Depth-Anything-3 3d835ec1a580 | Llevar píxeles a coordenadas 3D con profundidad relativa. Sin inferencia DA3. | [Apache-2.0](https://raw.githubusercontent.com/ByteDance-Seed/Depth-Anything-3/3d835ec1a5802d64a8b8b15f817a1ab54809bfe4/LICENSE) |
| 6 | VAST-AI-Research/TripoSR 107cefdc244c | Generar rayos de cámaras orbitales. Sin red TripoSR. | [MIT](https://raw.githubusercontent.com/VAST-AI-Research/TripoSR/107cefdc244c39106fa830359024f6a2f1c78871/LICENSE) |
| 7 | VAST-AI-Research/TripoSG fc5c40990181 | Extraer la frontera de ocupación. Sin inferencia TripoSG. | [MIT](https://raw.githubusercontent.com/VAST-AI-Research/TripoSG/fc5c40990181e2a756c4e0b1c2f4d6b5202faf8c/LICENSE) |
| 8 | wgsxm/PartCrafter 3d773bf02fad | Filtrar el volumen en CPU. Sin segmentación semántica por partes. | [MIT](https://raw.githubusercontent.com/wgsxm/PartCrafter/3d773bf02fad51c7ab31a5615573fec93b287b30/LICENSE) |
| 9 | VAST-AI-Research/UniRig 6793c6640ff0 | Muestrear 4096 puntos de la malla exportada. Sin esqueleto automático. | [MIT](https://raw.githubusercontent.com/VAST-AI-Research/UniRig/6793c6640ff01c8fb389f3993434124bb43d2933/LICENSE) |
| 45 | triton-inference-server/server 48cea53ff1be | Ordenar tres puntuaciones con la rutina numérica de Triton. Sin servidor. | [BSD](https://raw.githubusercontent.com/triton-inference-server/server/48cea53ff1bec002b0e7c1129b589427989f88c6/LICENSE) |
| 47 | temporalio/temporal 4ee57f7a43b5 | Ordenar tareas locales con la cola de Temporal. Sin servicio distribuido. | [MIT](https://raw.githubusercontent.com/temporalio/temporal/4ee57f7a43b50e5aff4e98771e2805b7cd2dc6ab/LICENSE) |
| 59 | tesseract-ocr/tesseract 5.5.0 | Marcar regiones de la planta PDF para revisión visual. Sin transcribir cotas. | [Apache-2.0](https://raw.githubusercontent.com/tesseract-ocr/tesseract/5.5.0/LICENSE) |
| 72 | cvg/LightGlue 5a650c444718 | Extraer RootSIFT para registrar dos versiones del render. Sin red LightGlue. | [Apache-2.0](https://raw.githubusercontent.com/cvg/LightGlue/5a650c444718caffc2669dc0094cde908f42dd73/LICENSE) |
| 84 | AcademySoftwareFoundation/OpenShadingLanguage 81c6fa49dfa0 | Compilar y renderizar el cierre de reflexión OSL en los anillos de la muestra. | [BSD](https://raw.githubusercontent.com/AcademySoftwareFoundation/OpenShadingLanguage/81c6fa49dfa04e815876672465e1e1e5e6ad9138/LICENSE.md) |
| 85 | mmp/pbrt-v4 20e41fd83789 | Usar radiancia espectral de cuerpo negro y curvas CIE para la luz principal. | [Apache-2.0](https://raw.githubusercontent.com/mmp/pbrt-v4/20e41fd83789f12550e2c31b2047898c9e20e46c/LICENSE.txt) |
| 86 | google/filament v1.56.0 | Compilar un material Filament móvil OpenGL. Falta probarlo en hardware. | [Apache-2.0](https://raw.githubusercontent.com/google/filament/v1.56.0/LICENSE) |
| 87 | microsoft/UVAtlas 3a7eaedb26de | Desplegar el sólido y comprobar las coordenadas UV antes de exportar. | [MIT](https://raw.githubusercontent.com/microsoft/UVAtlas/3a7eaedb26dec6c1a5b5321692b6da2a6902cd4c/LICENSE) |
| 90 | KhronosGroup/OpenXR-SDK-Source 040046ba7934 | Calcular dos proyecciones para un par de vistas. Sin prueba en visor XR. | [Apache-2.0](https://raw.githubusercontent.com/KhronosGroup/OpenXR-SDK-Source/040046ba7934bf01265b6e95b8a2bd674a2f20f9/LICENSE) |
| 144 | Kim2091/PBRify_Remix 190db5378909 | Interpretar parámetros de desenfoque, formato normal y sufijos del grafo. Texturas procedurales. | [CC0-1.0](https://raw.githubusercontent.com/Kim2091/PBRify_Remix/190db5378909749bdbad0f951b5724ba066ea32d/LICENSE) |
| 146 | microsoft/TRELLIS.2 75fbf0183001 | Guardar y releer la piel de vóxeles con sus colores. Sin inferencia TRELLIS.2. | [MIT](https://raw.githubusercontent.com/microsoft/TRELLIS.2/75fbf0183001ed9876c8dbb35de6b68552ee08bd/LICENSE) |
| 152 | Wan-Video/Wan2.2 1ea34ff48f87 | Dimensionar el video en múltiplos de 16. Sin generación neuronal Wan. | [Apache-2.0](https://raw.githubusercontent.com/Wan-Video/Wan2.2/1ea34ff48f87168174e12956e200b1d908b1c5ff/LICENSE.txt) |
| 153 | xinntao/Real-ESRGAN a4abfb2979a7 | Dividir la imagen para tomar muestras por parche. Sin superresolución. | [BSD](https://raw.githubusercontent.com/xinntao/Real-ESRGAN/a4abfb2979a7bbff3f69f58f58ae324608821e27/LICENSE) |
| 154 | hzwer/Practical-RIFE bbfd2ea90910 | Deformar vistas intermedias con flujo óptico de OpenCV. Sin pesos RIFE. | [MIT](https://raw.githubusercontent.com/hzwer/Practical-RIFE/bbfd2ea90910789a860ea3e2b32a240cd577b75e/LICENSE) |
| 155 | cvg/GeoCalib 1dedb29f94fc | Comprobar la reproyección con la cámara ideal. Sin calibración neuronal. | [Apache-2.0](https://raw.githubusercontent.com/cvg/GeoCalib/1dedb29f94fc11b896c5f572005978aeebccd67f/LICENSE) |
| 157 | advimman/lama 786f5936b27f | Reducir y erosionar la máscara antes de obtener el color. Sin relleno generativo. | [Apache-2.0](https://raw.githubusercontent.com/advimman/lama/786f5936b27fb3dacd2b1ad799e4de968ea697e7/LICENSE) |
| 200 | richzhang/PerceptualSimilarity 082bb24f84c0 | Medir PSNR y L2 tras decodificar el video. Sin distancia LPIPS. | [BSD](https://raw.githubusercontent.com/richzhang/PerceptualSimilarity/082bb24f84c091ea94de2867d34c4544f68e0963/LICENSE) |

El instalador extrae rutinas concretas mediante AST. Adapta aritmética de PBRT a funciones estándar de C++, votación k-NN a una sola CPU y clasificación de Triton a un vector en memoria. El sombreador integra la expresión de reflexión con una salida de cierre de Cycles. La función de filtrado de PartCrafter usa el núcleo uniforme de la fuente. La interpolación combina flujo de OpenCV con la deformación de Practical-RIFE. El grafo CC0 solo aporta parámetros de tratamiento de mapas. Los avisos y fuentes originales se mantienen en la caché local. Los materiales y las imágenes de prueba fueron generados por el taller.

### Herramientas y cabeceras de compilación

- Blender 4.3.2, programa externo de render con Cycles, OSL por CPU · [GPL](https://raw.githubusercontent.com/blender/blender/v4.3.2/doc/license/GPL-license.txt)
- OpenXR SDK 1.1.53, cabeceras para las matrices · [Apache-2.0](https://raw.githubusercontent.com/KhronosGroup/OpenXR-SDK/release-1.1.53/LICENSE)
- DirectXMath jun2026, cabeceras de UVAtlas · [MIT](https://raw.githubusercontent.com/microsoft/DirectXMath/jun2026/LICENSE)
- DirectX-Headers v1.621.0, tipos para UVAtlas · [MIT](https://raw.githubusercontent.com/microsoft/DirectX-Headers/v1.621.0/LICENSE)
- dotnet/runtime v8.0.0, cabecera sal.h · [MIT](https://raw.githubusercontent.com/dotnet/runtime/v8.0.0/LICENSE.TXT)
- Go 1.27.5, compilador externo de la cola local · [BSD-3-Clause](https://github.com/golang/go/blob/go1.27.5/LICENSE)

Las herramientas auxiliares son requisitos de construcción, sin entradas adicionales en el recuento. Blender y FFmpeg operan como procesos independientes. El visor conserva los avisos de Three.js y de la maqueta portable. El archivo de licencia de referencia no acredita por sí solo licencias de pesos ni autorización de distribución comercial de cualquier salida.
