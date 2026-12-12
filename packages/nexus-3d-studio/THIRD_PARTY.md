# Componentes utilizados en la prueba interna

Los dos inventarios describen candidatos. Los componentes directos de esta prueba se enumeran a continuación. Las versiones resueltas, los artefactos de instalación y sus huellas están en [uv.lock](uv.lock) y [package-lock.json](package-lock.json). No se descargan modelos generativos. Los archivos de Autodesk, cuentas, MCP, servicios y pesos de IA generativa permanecen fuera de esta prueba.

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

Los 13 mapas e iluminación de Poly Haven son recursos [CC0](https://polyhaven.com/license) fijados por SHA-256 y URL directa en [assets.json](assets.json). Se almacenan fuera de Git. Solo los productos derivados se entregan con la demostración.

La prueba se ejecuta con herramientas de desarrollo locales. Las licencias especiales de Python y Matplotlib están identificadas por separado a petición del encargo. Queda pendiente auditar todas las dependencias transitivas y avisos antes de cualquier distribución comercial. Ninguna entrada da de alta un proveedor ni otorga una excepción en Verdugo.
