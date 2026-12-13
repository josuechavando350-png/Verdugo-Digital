# Verdugo Digital 3D · estudio unificado

La ejecución partió de la maqueta de demostración ya validada en [plus.json](plus.json). El [comprobante](finish.json) vincula las salidas de esa versión con las 14 etapas siguientes. Se verificó el conjunto anterior, se copió sin modificar y se construyó la entrega en un directorio temporal. La etapa final duró 87.255 segundos. El tiempo excluye la preparación previa de la base y la grabación de pantalla.

## Catálogo depurado

Los archivos de fuentes y licencias tienen 161 registros cada uno. Se eliminaron 33 filas duplicadas y seis referencias excluidas. Se conservan los números originales para verificar la procedencia. El conjunto de identificadores coincide exactamente con la ejecución documentada en modo de demostración.

| Grupo | Fuentes | Interpretación |
|---|---:|---|
| Cadena previa | 137 | Bibliotecas, herramientas locales, módulos de prueba y modelos de la modalidad con terreno de laboratorio |
| Componentes del taller | 24 | Funciones específicas, plantillas o rutinas de evaluación ejecutadas con datos de la cadena |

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
| Móvil simulado | Chromium sin conexión a 390 × 844. Se reabrió una copia a 360 × 780. Sin errores de página ni solicitudes HTTP. Se probaron 17 descargas de 16 tipos en una sola página |
| Alcance | Tres objetos en las terrazas del módulo elegido, seguidos por 24 instancias en la maqueta. Se confirmó la asociación por módulo en los nodos GLB |
| Cambio de altura | Se cargó la imagen y se cambió la altura a 67 cm. GLB a 0.67 m, STL y DXF a 670 mm |
| Panel | Se modificaron estatus y precio. Una copia HTML en otra sesión conservó el módulo, el inventario actualizado y la pieza editable. Se volvió a cambiar el perfil y se retiraron las piezas |
| Entrega | Se abrieron los ZIP inicial y modificado. El GLB contiene el edificio, el predio, el jardín, las piezas colocadas y el inventario de cada módulo. La planta y el DXF de base coinciden byte a byte con el original |
| Integridad | El comando de lectura volvió a verificar la cadena. Coincidieron el comprobante y la huella del archivo móvil. El CRC de los once archivos del ZIP original pasó la verificación |
| Lighthouse móvil | En la compilación con otras tareas activas dio 81/100 de rendimiento y 100/100 de accesibilidad. Las tres [repeticiones consecutivas](mobile-product.json) sobre el mismo SHA dieron 85, 89, 87. Mediana de 87/100, con LCP mediano de 2.661 s. La meta de 90 no se alcanzó en todas las mediciones. Sin medir en teléfono físico |

El HTML tiene 25,256,151 bytes. El límite de peso de 15 MB corresponde a la malla web. El HTML también integra el código, los materiales, los planos y los datos de la maqueta.

## Comandos de la ejecución

Las descargas se verificaron con el instalador por fases. Los auxiliares nativos se compilaron localmente en Linux x86-64 con GCC y Go. El comando para reconstruir los auxiliares en otra instalación es `n3d forge-assets`. La ejecución documentada reanudó el proyecto con la versión CPU de PyTorch y el grupo de dependencias chain.

~~~sh
.venv/bin/python -B n3d product --project unificado --reuse fusion
.venv/bin/python -B n3d product --project unificado
.venv/bin/python -B n3d finish-check --project unificado
.venv/bin/python -B n3d inventory
.venv/bin/python -B n3d finish-report
.venv/bin/python -B -m unittest discover -v
~~~

Las tres mediciones adicionales usan Chromium, Lighthouse móvil con el perfil provided y copias idénticas del HTML. La grabación se obtuvo mediante `workshop_video.mjs` bajo el mismo aislamiento de red. Captura interacciones reales a cadencia de demostración. Los archivos privados permanecen en la entrega local. El manifiesto de finish registra las huellas de los archivos, las dependencias de cada tarea, los tiempos y las versiones. Las capturas de móvil y escritorio y la planta marcada permanecen en la carpeta de control. La grabación se entrega por separado del ZIP de once archivos.

## Regresión

Pasaron las 54 pruebas del módulo 3D y las 831 pruebas del proyecto principal. Se verificaron los dos filtros del informe interactivo y los 161 enlaces de referencia presentes en las fichas. No se consultaron los enlaces desde la maqueta.

## Pendientes

- Sustituir las vistas simuladas por material de campo con referencias medidas y aprobar la geometría real, la orientación, el inventario, las superficies y los acabados.
- Probar en Android físico el rendimiento, la memoria, la gestión de archivos, el material Filament y las copias portátiles. Comprobar en la escena las distancias libres alrededor de las piezas.
- Validar generación de objetos arbitrarios, fotomontaje, síntesis neuronal de imágenes y video, comparación perceptual con fotos reales y ejecución integral desde MCP. Las pruebas actuales no demuestran superioridad frente a otra plataforma.
- La prueba no publicó servicios, no contactó a terceros y no certifica aptitud comercial de modelos, pesos o planos.
