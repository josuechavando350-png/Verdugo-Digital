# Casa Marea · Reconstrucción en CPU

**Alcance de la prueba.** El terreno y el movimiento de cámara son sintéticos. El video dura 120 segundos y contiene 600 cuadros generados a 768 × 512. El algoritmo reconstruye a partir de los píxeles, la calibración de cámara y seis marcas con observaciones conocidas. Cuatro marcas ajustan la transformación métrica y dos sirven de control. La función original de elevación solo se consulta en la generación y en la evaluación. Ningún dato procede de un inmueble real.

Se repitió el proceso con la misma entrada, desde dos carpetas vacías. El [informe numérico](survey.json) guarda hashes de entradas, productos y capturas, versiones, tiempos, residuos de controles y métricas. Las dos pruebas usan la misma escena y el mismo video. No son dos ubicaciones distintas.

| Medición | Primera ejecución | Segunda ejecución |
| --- | ---: | ---: |
| Cámaras registradas | 40 de 40 | 40 de 40 |
| Puntos dispersos de COLMAP | 11,879 | 11,881 |
| Puntos tras filtros | 8,361 | 8,360 |
| Reproyección media | 0.174 px | 0.174 px |
| Pares de vistas con flujo óptico | 11 | 11 |
| Vértices de la superficie | 21,901 | 21,901 |
| Triángulos | 43,200 | 43,200 |
| Error absoluto mediano en altura | 7.85 mm | 7.89 mm |
| Percentil 95 del error de altura | 29.55 mm | 29.58 mm |
| Máximo del error de altura | 88.16 mm | 88.09 mm |
| PSNR antes y después del ajuste RGB | 19.718 a 19.808 dB | 19.717 a 19.806 dB |
| Reconstrucción y exportación | 67.82 s | 67.01 s |
| Ajuste de color y reempaquetado | 17.41 s | 17.07 s |

La primera ejecución emitió un aviso de liberación de memoria de BLAS al salir del proceso. Se repitió limitando los hilos de OpenMP y OpenBLAS a uno, sin que se repitiera el aviso. La entrega usa esta segunda ejecución. Los hashes entre ejecuciones pueden variar por el orden de registro y el procesamiento paralelo. El archivo de bloqueo recibió después una declaración explícita de nbformat, que ya estaba instalado con la misma versión.

## Qué valida cada control

- Los dos controles independientes miden la alineación de la cámara y la escala. La precisión del relieve se calcula por separado en **todos** los nodos, incluyendo los peores.
- El GLB y el GeoTIFF se reabrieron por separado. Su diferencia máxima respecto de las coordenadas numéricas previas a exportar quedó por debajo de 0.001 mm. Esa cifra mide transferencia entre archivos, no precisión con respecto al terreno.
- El modelo es una superficie de 36 × 24 m con paso de 20 cm. Su área tridimensional en la segunda prueba es 870.815 m². El GeoTIFF utiliza el origen ficticio del ejemplo en UTM 14N con altura relativa, sin datum vertical. Los estimados de corte y relleno corresponden a una intersección geométrica conceptual.
- Se estimaron gaussianas sobre el relieve y se ajustaron sus colores en CPU con gsplat y PyTorch en 128 pasos. Posiciones, escalas, opacidades y rotaciones quedaron fijas. Las cinco vistas reservadas para evaluar el ajuste RGB sí participan en la reconstrucción geométrica. Se evaluaron 103,545 muestras de color antes de la compresión SOG. La pequeña mejora observada no mide fotorrealismo ni equivale a entrenamiento volumétrico completo.
- Playwright abrió ambos HTML sin red en Chromium 158 con emulación táctil de 390 × 844. Probó las dos capas, ocultó y restauró el edificio, tomó dos puntos y abrió 21,901 gaussianas. La medición de interfaz fue 19.55 m. Se archivaron las capturas de malla, medición y gaussianas. El soporte inferior del edificio y el borde del terreno son recursos visuales, excluidos de la medición.

## Reproducción

Usar la instalación del [README](../README.md) con las salidas de la escena base ya generadas. Se necesitan GDAL 3.10.3 con PROJ 9.6.0, FFmpeg, las herramientas Node y Chromium. Los comandos se ejecutan desde el módulo. Todo el procesamiento es local y se realiza sin tarjetas gráficas. El grupo fit incluye el grupo survey. La descarga inicial de paquetes y recursos requiere red.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv sync --locked --group fit
uv run --locked --group fit python survey_fixture.py
uv run --locked --group fit python n3d survey out/survey-fixture/laboratorio.mp4 out/survey-fixture/control.json --project costa-prueba
uv run --locked --group fit python n3d fit out/survey-fixture/laboratorio.mp4 out/survey-fixture/control.json --project costa-prueba
node field.mjs out/costa-demo out/costa-prueba/survey out/Terreno-3D.html out/costa-prueba/fit
node verify-field.mjs out/Terreno-3D.html out/field-check
uv run --locked --group fit python n3d survey out/survey-fixture/laboratorio.mp4 out/survey-fixture/control.json --project segunda-prueba
uv run --locked --group fit python n3d fit out/survey-fixture/laboratorio.mp4 out/survey-fixture/control.json --project segunda-prueba
node field.mjs out/costa-demo out/segunda-prueba/survey out/Repeticion.html out/segunda-prueba/fit
node verify-field.mjs out/Repeticion.html out/repeat-check
uv run --locked --group fit python field_report.py
uv run --locked --group fit python -m unittest -v test_survey test_studio test_intake test_capture
uv run --locked --group fit python n3d inventory
```

Al omitir el último argumento de field.mjs, el visor usa las gaussianas geométricas sin ajuste de color. Si se proporciona el ajuste, se comprueba el manifiesto del levantamiento, el hash del SOG y que la métrica de validación haya mejorado. El cuaderno generado usa únicamente código fijo y verifica salidas locales.

## Límites de captura

La revisión de duración y una distancia conocida de `capture` es solo el primer filtro. La ruta calibrada `survey` requiere video local sin distorsión apreciable, tamaño de imagen, focal en píxeles, SHA-256 del video y puntos de control locales X, Y, Z identificables en dos o más vistas. Los índices de vistas van de 0 a 39 y corresponden a intervalos de 3 s. Las observaciones se proporcionan como [índice, píxel horizontal, píxel vertical]. Se requieren tres puntos no colineales y un cuarto independiente como mínimo. El ejemplo usa seis. Con una única longitud se puede establecer una escala, pero no verificar esta orientación y los errores de forma independiente.

Se rechazan escenas con cobertura insuficiente, controles inconsistentes o regiones sin soporte. La superficie supone suelo visible con una altura por posición horizontal. Vegetación densa, agua cambiante, paredes, voladizos y cámaras sin calibrar pueden invalidar esa hipótesis. No se utilizó GPS de campo, video del sitio real, GPU remota ni cuenta de Kaggle. Precisión en el sitio real, rendimiento en el teléfono físico, rendimiento volumétrico y fidelidad fotográfica siguen sin medir. La fase de captura real permanece abierta.
