# Verdugo Digital 3D · prueba de taller

La ejecución local partió de la maqueta de demostración ya validada en [plus.json](plus.json). El [comprobante](finish.json) vincula esa versión con 13 etapas de preparación, construcción y verificación. Se reutilizaron las salidas anteriores. Los 76.272 s de esta ejecución adicional excluyen instalación, preparación inicial de la base y grabación de pantalla.

## Recuento y alcance

| Grupo | Entradas | Interpretación |
|---|---:|---|
| Cadena previa | 137 | Bibliotecas, herramientas locales, módulos de prueba y modelos de la modalidad con terreno de laboratorio |
| Componentes del taller | 24 | Funciones específicas, plantillas o rutinas de evaluación ejecutadas con datos de la cadena |
| Repeticiones | 33 | Se atribuyen a la primera referencia |
| Excluidas | 6 | No se instalaron para resolver la función excluida |
| Total original | 200 | 167 orígenes distintos y 161 utilizados en algún grado |

El detalle de las 24 operaciones está en [registry.py](../forge/registry.py). La lista incluye la selección de tamaño de Wan, el formato de vóxeles de TRELLIS.2 y la preparación de imágenes de FLUX.2. Estos tres ejemplos ilustran por qué la cobertura de código no acredita modelos generativos completos. Las redes cuyos pesos aún requieren autorización se mantienen fuera de la instalación. BiRefNet usa los pesos ya verificados en la ampliación.

## Pruebas

| Control | Resultado observado |
|---|---|
| Muestra sintética | Render CPU de 512 × 512, iluminación de 4800 K, silueta de BiRefNet y 16 parches de color |
| Malla base | 37 888 vóxeles de superficie, 4032 caras, dos islas UV, 4096 puntos de control. Altura de 0.51 m tomada de la jardinera anterior |
| Exportación de referencia | Diferencia máxima de caja envolvente de 0.000013 mm entre la geometría paramétrica y el GLB reabierto. No mide la exactitud de una foto real |
| Video | 18 vistas y 18 intermedios de flujo óptico. PSNR mínimo de 41.21 dB al releer los cuadros comprimidos |
| Registro | 1114 correspondencias entre dos versiones del render. Error máximo de reproyección ideal de 0.00013 px. La profundidad es relativa |
| Plano | 12 zonas propuestas para inspección manual. Sin transcripción automática de cotas |
| Móvil simulado | Chromium sin conexión, pantalla de 390 × 844 y copia reabierta a 360 × 780. Se comprobaron 11 descargas, 8 fichas y 24 instancias. Sin errores de página ni solicitudes HTTP |
| Cambio de altura | Se cargó la imagen, se cambió la altura a 67 cm y se releyeron GLB a 0.67 m, STL y DXF a 670 mm |
| Panel | Se modificaron estatus y precio de prueba. Una nueva página abrió la copia portátil y conservó ambos valores y las 24 instancias del jardín |
| Integridad | Se repitió la validación de manifiestos sin regenerar las etapas. Los comprobantes coincidieron byte a byte |
| Pruebas de regresión | 48 del paquete y 831 del proyecto principal superadas |
| Lighthouse | 91 en el visor ampliado previo. Sin medir en el nuevo contenedor del taller ni en Android físico |

## Comandos de la ejecución

Las descargas se verificaron con el instalador por fases. Los auxiliares nativos se compilaron localmente en Linux x86-64 con GCC y Go. El comando para reconstruir los auxiliares en otra instalación es `n3d forge-assets`. La ejecución documentada reanudó el proyecto con la versión CPU de PyTorch y el grupo de dependencias chain.

~~~sh
.venv/bin/python -B n3d finish --project fusion
.venv/bin/python -B n3d finish-check --project fusion
.venv/bin/python -B n3d inventory --finish
.venv/bin/python -B n3d finish-report
.venv/bin/python -B -m unittest discover -v
~~~

La grabación se obtuvo mediante `workshop_video.mjs` bajo el mismo aislamiento de red. Captura interacciones reales a cadencia de demostración. Los archivos privados permanecen en la entrega local. El manifiesto de finish registra las huellas de los archivos, las dependencias de cada tarea, los tiempos y las versiones. El paquete también incluye las capturas de móvil y escritorio, la planta marcada y el registro de la grabación.

## Pendientes

- Sustituir las vistas simuladas por material de campo con referencias medidas y aprobar la geometría real, la orientación, el inventario, las superficies y los acabados.
- Probar en Android físico el rendimiento, la memoria, la gestión de archivos, el material Filament y las copias portátiles. Comprobar en la escena las distancias libres alrededor de las piezas.
- Validar generación de objetos arbitrarios, fotomontaje, síntesis neuronal de imágenes y video, comparación perceptual con fotos reales y ejecución integral desde MCP. Las pruebas actuales no demuestran superioridad frente a otra plataforma.
- La prueba no publicó servicios, no contactó a terceros y no certifica aptitud comercial de modelos, pesos o planos.
