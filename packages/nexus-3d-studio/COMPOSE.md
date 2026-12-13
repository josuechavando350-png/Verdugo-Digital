# Compositor de conjuntos

`n3d compose` convierte un pedido escrito en español en una propuesta completa de conjunto: reparto de departamentos, terreno, albercas, club de playa, lobby, planta amueblada del tipo de departamento e inventario por departamento. Es el paso que faltaba entre una frase y el archivo `site.json` que ya consume la cadena.

No ejecuta la cadena, no usa red, no carga pesos de IA y no guarda el texto del pedido. Solo conserva números y opciones reconocidas.

## Uso

~~~sh
.venv/bin/python n3d compose "Genera un desarrollo inmobiliario de lujo frente al mar, con 40 departamentos, albercas, vegetación tropical, interiores amueblados, iluminación ultrarrealista, recorrido cinematográfico, planos arquitectónicos, maqueta interactiva, página web y panel de ventas." --project marea-40
.venv/bin/python n3d product --project marea-40 --source out/_pedidos/marea-40/site.json --demo-terrain
~~~

La propuesta queda en `out/_pedidos/<proyecto>/`. Esa carpeta no choca con `product`, que exige un proyecto nuevo. Cada pedido necesita un identificador nuevo; una propuesta anterior nunca se reemplaza.

Cambiar una medida en la frase regenera todo: conjunto, planta, inventario, modelo y plano. Ejemplo: `módulos de 9.6 x 13 m` o `terreno de 110 x 50 m`.

## Qué entiende

| Dato | Ejemplos | Límite |
| --- | --- | --- |
| Departamentos | `40 departamentos`, `cuarenta unidades` | De 2 a 144. Obligatorio |
| Niveles | `5 niveles`, `cuatro pisos` | De 1 a 6. Si falta, se elige el reparto en módulos iguales |
| Recámaras | `3 recámaras` | De 1 a 3. Si falta, dos |
| Albercas | `albercas`, `una alberca`, `3 piscinas` | Hasta 4 |
| Medida del módulo | `módulos de 9 x 13 m` | Ancho hasta 14 m y fondo hasta 16 m, con mínimo según recámaras y nivel |
| Terreno | `terreno de 110 x 50 m` | Si no cabe, se informa la medida mínima |
| Nivel | `de lujo`, `premium` | Cambia medidas de módulo, terraza, altura y mobiliario |
| Entregas | render, recorrido, planos, maqueta, página web, panel, interiores amueblados, vegetación | Se anotan con la etapa de la cadena que las produce |

Lo que no reconoce se muestra en pantalla como `sin_interpretar` y en el archivo solo queda el conteo.

## Salidas

- `site.json`. Conjunto en el esquema `estate.Estate`, validado y sin traslapes.
- `programa.json`. Lo interpretado, los supuestos, las medidas, las entregas pedidas con su etapa, los datos que faltan y los límites.
- `inventario.csv`. Un renglón por departamento, sin precio y disponible.
- `interior-<tipo>.json`, `.glb`, `.dxf` y `.png`. Planta amueblada del tipo. El GLB está en metros con un nodo por mueble y sus medidas en `extras`, para sustituir cada volumen por un objeto de biblioteca.
- `conjunto.png` y `manifest.json` con las huellas SHA-256.

## Comprobaciones que hace antes de escribir

- El conjunto pasa el esquema de la cadena y `report()` no devuelve advertencias.
- Cada mueble queda dentro de su habitación, sin encimarse con otro, sin atravesar muros y sin estorbar la franja libre de 90 cm de cada puerta.
- Tamaños mínimos por habitación y holguras de paso de al menos 70 cm al pie de las camas y junto a la isla.
- La suma de habitaciones, muros y vanos cierra con el área útil con tolerancia de 0.001 m².

Si una comprobación falla no se escribe nada y el comando explica qué ajustar.

## Límites

- Conjunto y plantas conceptuales. Requieren revisión profesional antes de usarse en obra o en venta.
- El mobiliario son volúmenes paramétricos con medidas reales. No es modelado fotorrealista.
- Un solo tipo de departamento por conjunto y terreno rectangular con el frente en y=0.
- Sin escaleras, elevadores, pasillos ni estacionamiento. El esquema de la cadena no los tiene.
- La cadena lleva un registro de inventario por módulo. `inventario.csv` lleva uno por departamento y todavía no alimenta el panel.
- La planta amueblada todavía no se carga dentro del visor. El modelo de fachada conserva su fondo de madera a 1.85 m del vidrio.
- El DXF guarda la fecha de escritura, así que su huella cambia entre ejecuciones. Los demás archivos se repiten byte a byte.

## Lo medido

Los resultados están en [evidence/compose.json](evidence/compose.json). La cadena completa, el render de Blender y la prueba en un Android físico no se ejecutaron con esta propuesta.

## Ruta hacia el pedido de una sola instrucción

Lo que sigue se puede hacer en CPU con las licencias ya admitidas:

- Sustituir los volúmenes por muebles y plantas CC0 de una biblioteca fijada por huella.
- Cargar la planta amueblada en el visor y retirar el fondo de madera de la fachada.
- Llevar el inventario por departamento al panel.
- Varios tipos por conjunto, núcleos de circulación y estacionamiento en el esquema.
- Plantas, cortes y fachadas del conjunto en la lámina.

Lo siguiente necesita GPU y revisión de licencias de pesos antes de prometerlo: objetos 3D desde texto o fotos, entrenamiento de gaussianas, imágenes y video generativos, y renders de 4K en adelante en tiempos razonables.

Lo siguiente no se puede afirmar sin trabajo externo: simulación estructural validada, precisión de campo comprobada y modelos propios superiores a los servicios comerciales.
