# Ingeniería inversa

Radar de competencia de Verdugo Digital. Le das un **competidor** (su dominio) o un **nicho**
(giro + zona) y te entrega un **plan de mejora priorizado**, con la evidencia observada en cada
punto. Módulo `verdugo/ingenieria_inversa`, versión 0.1.0, sobre Verdugo 0.26.0.

Funciona solo con la biblioteca estándar de Python, así que corre igual en Termux, Codespaces o
cualquier Linux. Lo demás es opcional y se activa con su bandera:

| Opción | Requiere | Qué agrega |
| --- | --- | --- |
| Modo Nicho con buscador | `pip install ddgs` | Encuentra candidatos del giro y zona |
| `--render` | `pip install playwright` y `python -m playwright install chromium` | Lee el sitio con navegador: lo que se pinta con JavaScript (Wix, Next.js, botones de WhatsApp insertados) y las etiquetas que viven dentro de Tag Manager |
| `--lighthouse` | `npm install -g lighthouse` | Rendimiento, accesibilidad, buenas prácticas y SEO móviles de cada portada |
| `--palabras archivo.csv` | Exportación del Planificador de palabras clave | Búsquedas mensuales por palabra y quién la menciona |
| `--anterior datos.json` | Un reporte anterior | Qué cambió desde la última corrida |
| `--pdf` | `pip install weasyprint` | El reporte en PDF |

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

# Completo: navegador, Lighthouse, volúmenes y comparación contra el mes pasado
python -m verdugo ingenieria-inversa nicho --giro "abogados penalistas" --zona "CDMX" \
  --cliente tucliente.mx --excluir otrocliente.mx --render --lighthouse \
  --palabras planificador.csv --anterior reportes-ingenieria/2026-11-30_120000_abogados/ --execute

# Sin red: páginas guardadas (útil si un sitio bloquea o desde el teléfono)
python -m verdugo ingenieria-inversa html --cliente cliente.html=https://tucliente.mx/ \
  --competidor competidor.html=https://competidor1.mx/

# Catálogo de las 100 piezas
python -m verdugo ingenieria-inversa catalogo
python -m verdugo ingenieria-inversa catalogo dembrandt
```

Opciones comunes: `--paginas` (1 a 15 por sitio, 6 por omisión), `--salida` (carpeta de
reportes, `reportes-ingenieria/` por omisión, ignorada por Git), `--excluir` (dominios que nunca se
capturan, como tus propios clientes) y `--guardar-html` (guarda el HTML real en la carpeta del
reporte para calibrar; nunca entra a Git).

## Correrlo desde el teléfono con GitHub Actions

El workflow `Radar de ingeniería inversa` (`.github/workflows/radar-ingenieria.yml`) corre el radar
en un servidor de GitHub con navegador y Lighthouse instalados. Desde la app de GitHub o Chrome:
Actions → Radar de ingeniería inversa → Run workflow, llenas giro, zona y opciones, y el reporte
queda como artefacto privado por 7 días. Los parámetros viajan como variables de entorno y nada se
escribe en Git. El botón aparece cuando el workflow está en `main`.

Cada ejecución crea una carpeta nueva con permisos 0700 y escribe:

- `reporte.html`: el reporte para presentar, autocontenido, legible en celular.
- `reporte.md`: versión corta para copiar a un mensaje.
- `datos.json`: todo lo observado, sin el HTML crudo de los sitios.

## Qué revisa de cada sitio

44 revisiones en seis áreas, cada una con impacto, esfuerzo y la evidencia que la respalda:

| Área | Qué busca |
| --- | --- |
| Conversión | WhatsApp, teléfono con un toque, llamada a la acción en la portada, formulario, oferta de entrada, chat, agenda en línea |
| Medición | GA4, etiqueta de Google Ads, píxel de Meta, Tag Manager, Clarity/Hotjar, rastreo de llamadas |
| Confianza | Testimonios, aviso de privacidad, experiencia en cifras, credenciales, calificación en schema.org, equipo, garantía |
| SEO | Schema de negocio local, título, meta description, un solo H1, contenido, servicios uno por uno, blog, sitemap, Lighthouse SEO, Open Graph, canónica, texto alternativo |
| Local | Dirección, mapa embebido, horario |
| Técnica | HTTPS, celular, Lighthouse rendimiento y accesibilidad, respuesta del servidor, peso, HSTS, idioma, favicon |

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

En Modo Nicho se buscan varias variantes del giro y la zona: la zona equivalente (CDMX y Ciudad de
México) y, en ciudades grandes, algunas zonas con mucha oferta profesional (en CDMX: Polanco, Benito
Juárez, Coyoacán y Del Valle, siempre junto con la zona). Como la búsqueda es de México, los
dominios de otros países (`.com.ar`, `.es`, `.cl`…) se descartan: una subzona como «Santa Fe» sola
trajo despachos de Argentina. Si un motor de búsqueda falla o limita, `ddgs` prueba con los demás
(auto, DuckDuckGo, Bing, Brave, Yahoo y Mojeek) con pausa creciente. Después se revisa la portada de
los candidatos, en orden, hasta juntar el doble del top (máximo 40 portadas), se eligen los de mejor
puntuación digital y a esos se les hace la radiografía completa. Si una portada redirige a otro
dominio (por ejemplo de `.com` a `.mx`), se revisa ese dominio como candidato nuevo.

El reporte del Modo Nicho trae también la **visibilidad en buscadores**: en cuántas de las búsquedas
aparece cada competidor y el cliente, y su mejor lugar. Viene de los buscadores que consulta `ddgs`
con región México, así que sirve para comparar presencia entre sitios, no es la posición exacta en
Google ni mide tráfico. También marca los directorios que salen en los primeros tres lugares.

Los directorios, redes sociales, portales y sitios de gobierno se descartan dos veces: por dominio
conocido y por contenido de la portada. Por contenido cuentan el título de lista («Top 10…»,
«Encuentra los mejores…»), el texto de plataforma («¿Eres abogado? Haz crecer tu despacho»), una
lista numerada de negocios, titulares tipo «Los 10 mejores…», una portada de revista llena de
titulares largos, el sitio en inglés, un nombre de dominio de lista y los enlaces a muchos sitios
ajenos. Hacen falta dos señales, o una lista numerada o de rankings clara, para que un despacho que
dice «los mejores» en su título, o un estudio con sitio en inglés, no quede fuera. El reporte lista
cada descarte con su razón.

## Reglas fijas

- Solo `GET` a páginas públicas http/https, puertos 80 y 443, sin credenciales en la URL.
- DNS fijado por conexión e IP pública obligatoria (reutiliza `transport.resolve`).
- Respeta `robots.txt`. Si el servidor responde error al pedirlo, ese sitio no se captura.
- Sin `--render` no ejecuta JavaScript. Con `--render`, Chromium solo carga la misma URL ya
  permitida por robots.txt, con peticiones GET a hosts públicos, sin imágenes, sin descargas, sin
  service workers y sin salir del dominio. Bloquea los envíos de medición y anuncios (collect,
  píxeles, conversiones) para no ensuciar los datos del competidor.
- No envía formularios y no sigue redirecciones a otro dominio (si el sitio redirige a otro dominio,
  se pide usar ese dominio directamente).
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

Además, dos piezas que ya estaban en Verdugo ahora las usa el módulo: Playwright (`--render`) y
Lighthouse (`--lighthouse`).
| `referencia_sin_adaptador` | 54 | Registradas, sin código que las use: devuelven error si se piden |

**Registrar no es integrar.** El catálogo de 322 entradas de Verdugo no cambia. La revisión legal
de cada licencia sigue pendiente (`license_review: pending`).

## Límites

- Mide lo que está en el HTML público el día del reporte. No mide tráfico, gasto en anuncios,
  backlinks ni ventas.
- Sin `--render`, un sitio que se pinta solo con JavaScript puede leerse incompleto; el reporte lo
  avisa. Con `--render` la revisión de IP pública es previa: Chromium resuelve DNS por su cuenta.
- La velocidad es una sola medición desde donde corre Verdugo.
- Los anuncios comerciales de Meta en México no están en su API, y el dataset público de anuncios
  de Google en BigQuery solo cubre el Espacio Económico Europeo y Turquía: se revisan a mano.
- Las pruebas usan sitios sintéticos (`tests/fixtures/ingenieria_inversa`). Ninguna corrida contra
  sitios reales está certificada en este repositorio.
- La extracción de servicios, experiencia, precios y WhatsApp se calibró contra dos corridas reales
  (dos nichos de CDMX, noviembre de 2026). Lo aprendido quedó en `CalibracionTests` con HTML
  sintético: enlaces cortos de WhatsApp, contadores animados en «+0 años», el año del copyright
  confundido con «desde», nombres de proyectos confundidos con servicios y selectores de
  presupuesto de formularios confundidos con precios, teléfonos de plantilla («55 1234 5678»), el
  nombre del propio negocio, frases de venta, nombres de personas y de proyectos tomados como
  servicios, y montos de un artículo (UMA, multas, cuotas del gobierno) tomados como precios: un
  monto solo cuenta como precio si la misma oración habla de cobrar. Sigue siendo heurística:
  revisa la evidencia.
- Cuando Lighthouse no puede medir, el reporte dice la causa (por ejemplo `NO_FCP` o un rechazo
  HTTP 403 de protección contra bots) en vez de un código de salida.

## Lo que sigue

- Pasar los volúmenes por API (`google-ads-python` con `site_seed`) cuando haya token de
  desarrollador; hoy entran por el CSV del Planificador.
- Programar la corrida mensual por cliente (lista privada fuera de Git) y entregar el reporte por
  correo o Telegram.
- Agregar `dembrandt` (sistema de diseño del competidor) como operación local.
