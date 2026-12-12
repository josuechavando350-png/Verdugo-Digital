# Aceptación de la cadena mínima en CPU

La primera ejecución reproducible está en el commit 1fc0a05. La [evidencia](cpu-initial.json) incluye tiempos, dimensiones, hashes SHA-256 por salida y resultados del navegador. Las capturas y los archivos se entregaron en el ZIP de Casa Marea. El alcance es la envolvente rectangular ficticia de cuatro plantas.

| Criterio | Lectura de la primera ejecución | Resultado |
| --- | --- | --- |
| Cambiar el frente en 600 mm | STEP y DXF 600 mm, GLB 600.000381 mm, PDF 600.001060 mm | Dentro de 1 mm |
| Validador GLB | 0 errores en las dos variantes | Cumple |
| Tamaño máximo de 15 MB | 2,992,772 y 2,991,240 bytes | Cumple |
| Imagen de 1920 × 1080 | Cycles, reducción de ruido OIDN sobre EXR, inspección visual global y detalle a tamaño original. Sin grano persistente perceptible en las superficies revisadas | Cumple la inspección visual de la muestra |
| Playwright y Lighthouse | Render, modelo y planta en Chromium 390 × 844 con emulación táctil. 100 de 100 en ambas páginas locales | Cumple en emulación |

La valoración visual es subjetiva. No se midieron fidelidad contra una foto real, FPS en el teléfono del fundador ni precisión de obra. El movimiento de cámara y las nuevas texturas se vuelven a probar por separado.

Comandos desde el directorio del módulo, tras instalar los binarios y las versiones del README.

```sh
uv run --locked python n3d all
uv run --locked python n3d all variante.yaml
uv run --locked python n3d check
uv run --locked python n3d check variante.yaml
uv run --locked python compare.py
node portable.mjs out/costa-demo Casa-Marea.html
node verify-portable.mjs Casa-Marea.html
```
