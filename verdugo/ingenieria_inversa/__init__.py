"""Ingeniería inversa: radiografía de competidores y plan de mejora.

Entradas: un competidor (su dominio) o un nicho (giro + zona). Salida: un plan
de mejora priorizado, con evidencia observada en cada punto.

Límites que el módulo respeta siempre:
- Solo peticiones GET a páginas públicas, con DNS fijado e IP pública.
- Respeta robots.txt, no ejecuta JavaScript, no envía formularios y no sigue
  redirecciones a otros dominios.
- Lo que reporta es lo que se observó en el HTML; no es tráfico, gasto en
  anuncios ni resultados comerciales.
- Registrar una pieza del catálogo no es integrarla: las piezas sin adaptador
  devuelven error.
"""

VERSION = '0.1.0'
