# Nexus 3D Studio · rama 3D

Prueba de producción en CPU, separada del catálogo comercial, SQLite y MCP de Verdugo Digital. La demostración usa **Casa Marea**, un edificio ficticio de cuatro niveles. No contiene planos ni información de clientes. No despliega servicios, compra cómputo o activa cuentas.

## Ver la prueba

Una única escena genera dos representaciones del mismo edificio. CadQuery hace los sólidos y su teselado. El STEP alimenta la planta DXF. El dibujo reabierto produce el PDF vectorial. Blender lee el GLB maestro, incorpora escenografía, calcula la visibilidad del sol por vértice y entrega una variante GLB junto al archivo de trabajo de Cycles. El render EXR se filtra en luz lineal con OIDN y se convierte a PNG mediante AgX. La lámina combina esa imagen y la planta. La web carga los controles de Three.js solo cuando se abre el modelo.

- [Escena base](scene.yaml) y [variante de 600 mm](variante.yaml)
- [Lecturas, rendimiento y SHA-256 de las salidas](evidence.json)
- [Componentes y licencias](THIRD_PARTY.md) y [mapas de Poly Haven](assets.json)
- [Dos listas de 100 referencias](sources.csv)

El campo `canonical_id` remite a la primera aparición de cada repositorio. Hay 33 coincidencias por propietario y nombre sin distinguir mayúsculas, 67 incorporaciones y 167 proyectos únicos. Mapbox Earcut y su envoltorio de Python tienen repositorios distintos. El campo `old_reference_sha` identifica la revisión documental anterior, no una dependencia instalada. Las referencias de la primera lista ausentes de la segunda quedan en reserva, salvo el filtro OIDN usado en la prueba. Las restricciones del encargo prevalecen sobre la selección inicial. No se ejecuta el inventario ni se contabiliza como integración.

## Reproducir en un entorno de agente Linux x86-64

Se probaron Python 3.12, uv 0.13.13, Node 24, Blender 4.3.2 con Cycles y su importador glTF, Open Image Denoise 2.3.3 y Typst 0.15.1. Los tres ejecutables externos se resuelven por PATH. Usar un navegador Chromium compatible mediante CHROME_PATH o la instalación de Playwright. Los binarios nativos no se ejecutan en el teléfono.

```sh
cd packages/nexus-3d-studio
uv sync --locked
npm ci --ignore-scripts --no-audit --no-fund
uv run --locked python n3d assets
uv run --locked python -m unittest -v test_studio
uv run --locked python n3d all
uv run --locked python n3d all variante.yaml
uv run --locked python compare.py
node portable.mjs out/costa-demo Casa-Marea.html
node verify-portable.mjs Casa-Marea.html
```

El HTML portátil integra la imagen, la planta y el GLB. Descargarlo y abrirlo en un navegador con JavaScript y WebGL 2. El ZIP web normal, en cambio, requiere un servidor HTTP. El recorrido QR de la lámina permanece desactivado si no se proporciona una URL pública en la variable opcional N3D_TOUR.

## Edición y controles

Editar `building.width` en metros en `scene.yaml` y repetir `n3d all`. Se acepta el subconjunto JSON de YAML 1.2, sin etiquetas, referencias ni claves duplicadas. Se validan dimensiones, niveles, cámara, reloj con zona y materiales. Por ahora solo se admite la plantilla rectangular con terraza.

Cada comando escribe en `out/<proyecto>/<etapa>/`. El manifiesto incluye hashes de los archivos, referencias a las entradas, versiones y tiempo. Los comandos individuales reconstruyen sus dependencias. `n3d check` examina las entregas existentes, rechaza cambios de escena y archivos alterados, y ejecuta Playwright y Lighthouse sobre el sitio local. Si se piden todas las salidas, `all` incluye ese control. Un error devuelve un estado de proceso distinto de cero. Los resultados anteriores nunca deben considerarse actuales si el proceso falla. La carpeta de salida es para uso local de confianza y una ejecución a la vez.

La comprobación geométrica abarca ancho y fondo de la envolvente. Se leen sólidos STEP, posiciones binarias GLB, polilíneas y cotas DXF, y segmentos vectoriales de la planta PDF A3 a 1:100. En documentos planos, la altura se lee como rótulo. La lámina no es un plano de obra. El mar, las plantas y el mobiliario pertenecen a la ambientación, no al sólido técnico. Lighthouse mide la entrada al sitio, no la tasa de cuadros 3D. La prueba portátil es independiente de la del sitio.

## Límites

La fase 1 sigue abierta para revisión visual. El sombreado web es una aproximación de visibilidad solar por vértice. Faltan texturas KTX2 y UV métricas del visor, cámara de recorrido, terreno y vegetación de producción, prueba en el Android real y revisión de dependencias transitivas. Sin referencia fotográfica, la fidelidad a un lugar real queda sin medir. No se han iniciado las fases 2–6 de importación de planos, captura, generación con IA, operación remota y control avanzado. El control local de esta prueba no publica ni certifica entregas.
