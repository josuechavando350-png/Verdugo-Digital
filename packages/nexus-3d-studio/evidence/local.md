# Casa Marea · verificación local

Las dos fachadas son variantes sintéticas de un edificio de cuatro niveles. El paquete privado contiene los archivos de prueba, las capturas de pantalla y SHA256SUMS.txt. El repositorio conserva las [mediciones geométricas y hashes](../evidence.json), la [comprobación del recorrido y de la aprobación](local.json), los [cinco ensayos de entrada](plan-in.json) y la [prueba local de video](capture-local.json).

## Producción y visor

| Criterio | Resultado observado |
| --- | --- |
| Frente de 21.6 a 22.2 m | Cambio leído de 600 mm en STEP y DXF, 600.000381 mm en ambos GLB y 600.001060 mm en PDF. Tolerancia de 1 mm |
| GLB web | 4,237,044 y 4,234,924 bytes. Máximo de 15,000,000 |
| glTF Validator 2.0.0-dev.3.10 | 0 errores y 6 advertencias en cada uno. El validador desconoce KHR_texture_basisu y el tipo image/ktx2. Se preservan los informes completos |
| KTX2 | Tres mapas ETC1S de 1024 × 1024, 11 niveles de resolución por mapa. Se comprueban con Basis Universal y se cargan los tres en el navegador |
| Imagen | 1920 × 1080, Cycles y OIDN. En la vista general y el detalle inspeccionado de la base no se aprecia grano persistente. Evaluación visual subjetiva |
| Recorrido | 96 cuadros decodificados distintos, 24 fps, 4 s, 960 × 540. Codificación y render de video en 935.258 s de esta ejecución CPU |
| Sitio con recorrido | Lighthouse móvil 98 de 100, LCP 1,808.406 ms y CLS 0.0762 |
| Sitios sin video | Lighthouse móvil 100 de 100 en ambos. LCP 1,670.966 y 1,655.838 ms |
| HTML portátil | Playwright en modo sin conexión cargó el modelo, las tres texturas, el plano y el MP4. Pruebas de avance manual, desplazamiento hacia delante y retroceso |
| Teléfono físico, FPS de interacción y similitud fotográfica con el sitio | Sin medir |

Lighthouse 13.0.1 midió la carga inicial de la página sobre HTTP local. La interacción se probó por separado en Chromium 158 con emulación táctil de 390 × 844. El ZIP incluye las capturas en check, tour-qa y review-test. Los materiales de la web son aproximaciones del render.

## Entrada de planos

Se dibujó una envolvente sintética de 21.6 por 10.8 m. En DXF, DWG R2010 e IFC se recuperaron ambas longitudes exactas con la precisión indicada. En PDF vectorial se leyeron 21.600001 y 10.800000 m. En la copia rasterizada con escala conocida se midieron 21.626732 y 10.832123 m. El error del escaneo llegó a 32.123 mm. La cifra corresponde a una sola prueba de laboratorio. Los escaneos de clientes quedan sin medir.

La planta PDF de la propia maqueta produjo 17 contornos candidatos. En una prueba automatizada, al elegir otro contorno se borraron las entradas y al editar una cota se invalidó el consentimiento. El formulario no permitió exportar sin revisar. Con una confirmación sintética de 21.6 por 10.8 m, se generaron sólidos nuevos y se reabrieron el DXF y el PDF derivados. La desviación máxima de la envolvente fue de 0.000611 mm redondeada hacia arriba. El importador rechazó una fuente alterada, hashes distintos, datos fuera de rango, consentimiento falso y selección inexistente. La confirmación solo aplica a frente y fondo.

La conversión de un DWG de prueba creado como R2000 produjo una sección de entidades vacía y fue rechazada. Se comprobó la ruta completa con un DWG R2010. No se presume compatibilidad con todas las revisiones de DWG.

## Captura y pruebas de regresión

Se generaron cuatro clips sintéticos de baja resolución para probar la admisión local. Los casos de 8 s, imagen fija y escala ausente quedaron incompletos. El clip de 120 s en movimiento y con referencia declarada pasó a revisión visual tras 240 muestras. No hubo carga remota ni reconstrucción. Solapamiento, escala del terreno, precisión y costo de GPU siguen sin medir.

Pasaron 12 pruebas unitarias del módulo y 829 del repositorio raíz. La compilación del sitio con Basis Universal se repitió para las dos variantes. El cambio de codificador excluye KTX-Software y el componente con condiciones especiales de Ericsson.

## Reproducción

La ejecución de esta revisión usó `n3d video` con la escena base y el ejecutor de etapas del módulo para reutilizar los mismos manifiestos de modelo y escena al rehacer las salidas dependientes. Se ejecutaron `n3d all variante.yaml`, `n3d check`, `n3d check variante.yaml`, `compare.py` y las pruebas de importación del README. Los manifiestos conservan las huellas de las versiones de documentación y archivos de bloqueo disponibles en el momento de cada etapa. Una regeneración puede producir hashes diferentes por marcas de tiempo y compilación. Los controles se basan en las lecturas y los archivos de cada ejecución.

Para recrear el recorrido desde cero, usar una copia de scene.yaml con video dentro de outputs y ejecutar all. Después de terminar la revisión sintética del README se pueden ejecutar estos controles en una carpeta de salida nueva.

```sh
uv run --locked python -m unittest -v test_studio test_intake test_capture
uv run --locked python test_intake.py
uv run --locked python test_capture.py
node portable.mjs out/costa-demo Casa-Marea-3D.html --video
node verify-portable.mjs Casa-Marea-3D.html
node tour-site.mjs out/costa-demo out/tour-site
mkdir -p out/tour-qa
node mobile.mjs out/tour-site out/tour-qa
uv run --locked python report_local.py Casa-Marea-3D.html
```

En la raíz de Verdugo Digital se ejecutó `python -m unittest discover -s tests -v`. No se modificaron main, la configuración de despliegue ni el catálogo comercial.
