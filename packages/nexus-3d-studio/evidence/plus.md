# Ampliación local del estudio 3D

[Registro comprobable](plus.json) · [Cadena base](chain.json) · [Fuentes de la ampliación](../plus/lock.json)

Se validaron nuevamente los manifiestos de la escena y los 118 archivos con hash de la cadena base. Las etapas agregadas consumieron esas salidas y generaron otros 28 archivos. La ejecución de la ampliación tomó 87.616 segundos en el agente de prueba. Esta duración excluye la preparación de herramientas, la cadena base y la grabación del video. Los archivos de proyecto, las capturas y los contactos permanecen en la entrega privada.

| Control | Resultado medido |
| --- | --- |
| Inventario | 137 de 161 orígenes, incluidos 10 adicionales. Quedan 17 en revisión de pesos y 7 en reserva |
| Integridad | Se releyeron las salidas locales y la verificación produjo exactamente el mismo JSON |
| Modelo IFC4 | IDS 1.0 aceptado. Se cotejaron 24 nombres únicos de espacios con las combinaciones esperadas de módulo y nivel |
| Cinemática | 24 grupos de siete lamas, dos segundos, 121 muestras. Doce grupos llegaron a 60° y doce quedaron limitados a 5.88° antes de una interferencia geométrica |
| Sol directo | 33 696 rayos sobre 24 terrazas, tres días de muestra, orientación supuesta |
| Cámara | Ocho paradas y 169 posiciones. Máximo absoluto proyectado de las esquinas frontales en coordenadas normalizadas de 0.622 o menos |
| Flora conceptual | 24 helechos de maceta y 24 palmeras de ambientación. Validador glTF sin errores ni avisos |
| Primer plano | BiRefNet con 754 tensores. El 26.664 % del render supera el umbral de opacidad del 50 %. La precisión contra una máscara humana sigue sin medir |
| Nube LAS | 8 359 puntos del ejercicio sintético, lectura de retorno RGB exacta. Diferencia máxima de 1 mm por eje frente al PLY |
| OBJ de edición | 1 076 cuadriláteros a partir de 66 000 triángulos. Se cruzaron 32 917 de 33 371 rayos verticales. Diferencia absoluta de altura de 25.1 mm en el percentil 95 y máxima de 67.59 mm en los cruces. Quedaron 454 muestras sin cruce |
| Navegador | Chromium simulado, 390 × 844. Cero solicitudes externas, cero errores. 14 descargas verificadas por SHA-256. El precio y el estado de prueba sobrevivieron la recarga y la apertura de una copia en otro contexto |
| Velocidad de laboratorio | Lighthouse 13.0.1 mediante tubería local. Rendimiento 91, accesibilidad 100 y LCP 2.804 s. El diagnóstico marcó el desglose de LCP para revisión. El HTML autónomo pesa 21 800 657 bytes. El modelo móvil y el jardín pesan individualmente menos de 15 MB |
| Video | 734 cuadros, 780 × 1688, 24 fps. Se verificó la huella del visor antes y después de la captura |

Las medidas de la nube y la malla comparan dos representaciones del mismo ensayo sintético. La reconstrucción del sitio real, el error en campo, la respuesta en un teléfono físico y LPIPS frente a fotografía siguen sin medir. El giro propuesto es hipotético y las interferencias dependen del diseño aproximado del croquis. Se deben revisar dimensiones, orientación, límites, datos de venta, materiales y derechos de distribución antes de su uso comercial. No se habilitaron otras familias de pesos ni servicios externos.

## Repetir con el paquete privado

Extraer las carpetas `estate` y `chain` en un identificador de proyecto nuevo bajo `out`. Conservar las rutas internas. Los comandos ejecutados para la ampliación se reproducen desde la carpeta del módulo con las herramientas indicadas en el [manual](../README.md).

~~~sh
uv sync --locked --group chain
.venv/bin/python n3d plus-assets
.venv/bin/python n3d chain-check --project fusion
.venv/bin/python n3d plus --project fusion
.venv/bin/python n3d plus-check --project fusion
.venv/bin/python n3d chain-video --project fusion --plus
.venv/bin/python n3d chain-report --project fusion --plus
.venv/bin/python n3d inventory
.venv/bin/python -m unittest discover -v
~~~

Si el paquete ya incluye `plus`, basta con verificarlo usando `plus-check`. El archivo `SHA256.txt` del paquete especifica los hashes de cada resultado. El registro público contiene solo métricas agregadas, identificadores del catálogo y huellas de comprobación.
