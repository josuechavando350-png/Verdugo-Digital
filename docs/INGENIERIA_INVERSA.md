# Ingeniería inversa

Radar de competencia de Verdugo Digital. Le das un **competidor** (su dominio) o un **nicho**
(giro + zona) y te entrega un **plan de mejora priorizado**, con la evidencia observada en cada
punto. Módulo `verdugo/ingenieria_inversa`, versión 0.1.0, sobre Verdugo 0.26.0.

Funciona solo con la biblioteca estándar de Python, así que corre igual en Termux, Codespaces o
cualquier Linux. Dos bibliotecas son opcionales: `ddgs` (búsqueda del Modo Nicho) y `WeasyPrint`
(PDF).

## Los tres modos

```sh
# Ver el plan sin tocar la red (destinos, presupuesto y reglas)
python -m verdugo ingenieria-inversa competidor --cliente tucliente.mx \
  --competidor competidor1.mx --competidor competidor2.com.mx

# Ejecutarlo de verdad
python -m verdugo ingenieria-inversa competidor --cliente tucliente.mx \
  --competidor competidor1.mx --competidor competidor2.com.mx --execute

# Modo Nicho: encuentra a los 5 más fuertes y los compara con tu cliente
python -m pip install ddgs
python -m verdugo ingenieria-inversa nicho --giro "abogados penalistas" --zona "CDMX" \
  --cliente tucliente.mx --top 5 --execute

# Modo Nicho con tu propia lista (sin buscador): un dominio por línea
python -m verdugo ingenieria-inversa nicho --giro "dentistas" --zona "Polanco" \
  --dominios mis-competidores.txt --cliente tucliente.mx --execute

# Sin red: páginas guardadas (útil si un sitio bloquea o desde el teléfono)
python -m verdugo ingenieria-inversa html --cliente cliente.html=https://tucliente.mx/ \
  --competidor competidor.html=https://competidor1.mx/

# Catálogo de las 100 piezas
python -m verdugo ingenieria-inversa catalogo
python -m verdugo ingenieria-inversa catalogo dembrandt
```

Opciones comunes: `--paginas` (1 a 15 por sitio, 6 por omisión), `--salida` (carpeta de
reportes, `reportes-ingenieria/` por omisión, ignorada por Git) y `--pdf` (requiere WeasyPrint).

Cada ejecución crea una carpeta nueva con permisos 0700 y escribe:

- `reporte.html`: el reporte para presentar, autocontenido, legible en celular.
- `reporte.md`: versión corta para copiar a un mensaje.
- `datos.json`: todo lo observado, sin el HTML crudo de los sitios.

## Qué revisa de cada sitio

41 revisiones en seis áreas, cada una con impacto, esfuerzo y la evidencia que la respalda:

| Área | Qué busca |
| --- | --- |
| Conversión | WhatsApp, teléfono con un toque, llamada a la acción en la portada, formulario, oferta de entrada, chat, agenda en línea |
| Medición | GA4, etiqueta de Google Ads, píxel de Meta, Tag Manager, Clarity/Hotjar, rastreo de llamadas |
| Confianza | Testimonios, aviso de privacidad, experiencia en cifras, credenciales, calificación en schema.org, equipo, garantía |
| SEO | Schema de negocio local, título, meta description, un solo H1, contenido, servicios uno por uno, blog, sitemap, Open Graph, canónica, texto alternativo |
| Local | Dirección, mapa embebido, horario |
| Técnica | HTTPS, celular, respuesta del servidor, peso de la portada, HSTS, idioma, favicon |

Además saca la **oferta visible** (servicios, precios, llamadas a la acción, oferta de entrada,
experiencia que presume, contacto), la **tecnología** (CMS, píxeles, chats, hosting) con los IDs
públicos de sus etiquetas, y los **temas que la mayoría de la competencia trabaja y tu cliente no
menciona**.

Cada revisión vale ✓ (lo hace), ✗ (no se encontró) o ? (no se puede saber desde el HTML). Solo ✗
cuenta como brecha. Por ejemplo, si un sitio tiene Google Tag Manager, su etiqueta de Ads puede
vivir adentro: se marca ?, no ✗.

## Cómo se ordena el plan

`prioridad = impacto × 2 + (parte de competidores que ya lo hacen) × 3 − esfuerzo`, con impacto y
esfuerzo en 3, 2 y 1. Es una regla fija y explicable, no un modelo que prometa resultados. Lo que
nadie de la competencia hace aparece al final como oportunidad para diferenciarte. Sin `--cliente`,
el plan son las prácticas que ya usa la competencia.

En Modo Nicho se revisa la portada de hasta 20 candidatos (tres por cada lugar del top), se eligen
los de mejor puntuación digital y a esos se les hace la radiografía completa. Los directorios,
redes sociales, portales y sitios de gobierno se descartan porque no son el sitio del competidor.

## Reglas fijas

- Solo `GET` a páginas públicas http/https, puertos 80 y 443, sin credenciales en la URL.
- DNS fijado por conexión e IP pública obligatoria (reutiliza `transport.resolve`).
- Respeta `robots.txt`. Si el servidor responde error al pedirlo, ese sitio no se captura.
- No ejecuta JavaScript, no envía formularios y no sigue redirecciones a otro dominio (si el sitio
  redirige a otro dominio, se pide usar ese dominio directamente).
- Hasta 1 MiB por respuesta (2 MiB descomprimida), solo HTML, 1 segundo de pausa por host.
- Sin `--execute` no hay red. Con `--execute` se exige rol `operator` y el interruptor de pago del
  tenant activo (`subscriptions.check`).
- El MCP **no** expone herramientas de este módulo: navegar a destinos externos desde un asistente
  está fuera de la política de Verdugo.
- Las huellas de tecnología están escritas para Verdugo; no se copian los datos GPL de Wappalyzer.

## Las 100 piezas

`sources/ingenieria-inversa.json` registra los 20 + 80 repositorios elegidos, todos con licencia
permisiva (MIT, Apache-2.0, BSD, 0BSD o PostgreSQL), nota 9 o 10, capa del radar y commit fijado
el 30 nov 2026. `verdugo/ingenieria_inversa/catalogo.py` lo valida y falla cerrado.

| Estado | Piezas | Qué significa |
| --- | --- | --- |
| `en_catalogo_verdugo` | 44 | Ya estaban entre las 322 de Verdugo; se enlazan por su ID |
| `opcional_en_modulo` | 2 | `ddgs` y `WeasyPrint`, usadas por este módulo si están instaladas |
| `referencia_sin_adaptador` | 54 | Registradas, sin código que las use: devuelven error si se piden |

**Registrar no es integrar.** El catálogo de 322 entradas de Verdugo no cambia. La revisión legal
de cada licencia sigue pendiente (`license_review: pending`).

## Límites

- Mide lo que está en el HTML público el día del reporte. No mide tráfico, gasto en anuncios,
  backlinks ni ventas.
- Un sitio que se pinta solo con JavaScript puede leerse incompleto; el reporte lo avisa.
- La velocidad es una sola medición desde donde corre Verdugo.
- Los anuncios comerciales de Meta en México no están en su API, y el dataset público de anuncios
  de Google en BigQuery solo cubre el Espacio Económico Europeo y Turquía: se revisan a mano.
- Las pruebas usan sitios sintéticos (`tests/fixtures/ingenieria_inversa`). Ninguna corrida contra
  sitios reales está certificada en este repositorio.

## Lo que sigue

- Usar las piezas que ya están en Verdugo: ideas de palabras clave del dominio del competidor con
  `google-ads` (site_seed), Lighthouse por sitio y vigilancia con `changedetection`.
- Agregar `dembrandt` (sistema de diseño del competidor) como operación local con su perfil.
- Correr el radar cada mes por cliente desde el worker y comparar contra el mes anterior.
- Mostrar los reportes en el panel (solo lectura).
