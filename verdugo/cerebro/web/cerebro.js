/* Motor del cerebro de Verdugo Digital para el panel. Gemelo de los módulos
   Python de verdugo/cerebro: mismos datos, mismos resultados. Si cambias una
   regla aquí, cámbiala allá; tests/test_cerebro_panel.py compara ambos. */
(function (raiz) {
  'use strict';
  let D = null;
  const CONTABLES = ['cumple', 'parcial', 'falta', 'alerta'];
  const VACIAS = ['de', 'la', 'el', 'los', 'las', 'en', 'que', 'por', 'para', 'con', 'una', 'un', 'del', 'como', 'mas', 'se', 'lo', 'al', 'es', 'su', 'mi', 'tu', 'no'];

  function usar(datos) { D = datos; }
  function fallo(mensaje) { const e = new Error(mensaje); e.name = 'CerebroError'; throw e; }
  function tiene(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function normalizar(t) { return t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function tokens(t) { return normalizar(t).match(/[a-z0-9]+/g) || []; }
  function crudas(t) { return t.split(/[ \t\n\r ]+/).filter(Boolean); }
  function oraciones(t) { return t.split(/[.!?…\n]+/).filter(function (o) { return tokens(o).length > 0; }); }
  function esNumero(t) { return /^[0-9]+$/.test(t); }
  function redondear(v, d) { const e = Math.pow(10, d); return Math.floor(v * e + 0.5) / e; }
  function largo(t) { return Array.from(t).length; }

  function coincidencias(patrones, toks, crudo) {
    const unido = ' ' + toks.join(' ') + ' ';
    const bajo = crudo.toLowerCase();
    const vistos = [];
    patrones.forEach(function (p) {
      let hallado;
      if (p.charAt(0) === '=') hallado = bajo.indexOf(p.slice(1)) >= 0 ? [p.slice(1)] : [];
      else if (p.indexOf(' ') >= 0) hallado = unido.indexOf(' ' + p + ' ') >= 0 ? [p] : [];
      else if (p.charAt(p.length - 1) === '*') { const raizP = p.slice(0, -1); hallado = toks.filter(function (t) { return t.indexOf(raizP) === 0; }); }
      else hallado = toks.indexOf(p) >= 0 ? [p] : [];
      hallado.forEach(function (h) { if (vistos.indexOf(h) < 0) vistos.push(h); });
    });
    return vistos;
  }

  function buscarSecuencia(toks, parte) {
    if (!parte.length) return -1;
    for (let i = 0; i + parte.length <= toks.length; i++) {
      let igual = true;
      for (let j = 0; j < parte.length; j++) if (toks[i + j] !== parte[j]) { igual = false; break; }
      if (igual) return i;
    }
    return -1;
  }

  function porcentaje(v) {
    const c = Math.floor(v * 10000 + 0.5), entero = Math.floor(c / 100), resto = c % 100;
    if (!resto) return String(entero);
    return (entero + '.' + String(resto).padStart(2, '0')).replace(/0+$/, '');
  }

  function hayNumero(toks, crudo) { return toks.some(esNumero) || crudo.indexOf('$') >= 0 || crudo.indexOf('%') >= 0; }

  const TIPOS = {
    inicio: function (r, c) {
      const primeras = c.crudas.slice(0, r.ventana), inicio = primeras.join(' '), toks = tokens(inicio), presentes = [];
      r.senales.forEach(function (s) {
        let ok;
        if (s === 'pregunta') ok = inicio.indexOf('?') >= 0 || inicio.indexOf('¿') >= 0;
        else if (s === 'numero') ok = hayNumero(toks, inicio);
        else ok = coincidencias(c.lex[s], toks, inicio).length > 0;
        if (ok) presentes.push(c.senales[s]);
      });
      const relleno = r.relleno ? coincidencias(c.lex[r.relleno], tokens(primeras.slice(0, 6).join(' ')), '') : [];
      const n = presentes.length;
      let estado;
      if (relleno.length) estado = n >= 2 ? 'parcial' : 'falta';
      else estado = n >= 2 ? 'cumple' : n === 1 ? 'parcial' : 'falta';
      return [estado, presentes.concat(relleno.map(function (x) { return 'relleno: ' + x; })), n];
    },
    lexico: function (r, c) {
      const hallado = coincidencias(c.lex[r.lexico], c.toks, c.crudo), n = hallado.length;
      let estado = n >= r.cumple ? 'cumple' : n >= r.parcial ? 'parcial' : 'falta';
      let evidencia = hallado.slice(0, 8);
      if (r.contra) {
        const contra = coincidencias(c.lex[r.contra], c.toks, c.crudo);
        if (contra.length && contra.length >= n && estado === 'cumple') estado = 'parcial';
        evidencia = evidencia.concat(contra.slice(0, 4).map(function (x) { return 'apaga: ' + x; }));
      }
      return [estado, evidencia, n];
    },
    final: function (r, c) {
      const alFinal = coincidencias(c.lex[r.lexico], c.toks.slice(-r.ventana), '');
      const enTodo = coincidencias(c.lex[r.lexico], c.toks, '');
      let estado;
      if (alFinal.length) estado = alFinal.length <= r.max ? 'cumple' : 'parcial';
      else estado = enTodo.length ? 'parcial' : 'falta';
      return [estado, (alFinal.length ? alFinal : enTodo).slice(0, 8), alFinal.length];
    },
    marca: function (r, c) {
      if (!c.marca.length) return ['sin-dato', [], null];
      const posicion = buscarSecuencia(c.toks, c.marca);
      if (posicion < 0) return ['falta', [], null];
      const fraccion = redondear(posicion / Math.max(1, c.toks.length), 2);
      return [fraccion <= r.fraccion ? 'cumple' : 'parcial', [], fraccion];
    },
    concreto: function (r, c) {
      const numeros = c.toks.filter(esNumero), genericos = coincidencias(c.lex[r.genericos], c.toks, c.crudo);
      const puntos = (hayNumero(c.toks, c.crudo) ? 1 : 0) + (genericos.length ? 0 : 1);
      return [['falta', 'parcial', 'cumple'][puntos], genericos.slice(0, 6).map(function (g) { return 'frase de cajón: ' + g; }), numeros.length];
    },
    prohibido: function (r, c) {
      const hallado = coincidencias(c.lex[r.lexico], c.toks, c.crudo);
      return [hallado.length ? 'alerta' : 'cumple', hallado.slice(0, 8), hallado.length];
    },
    oraciones: function (r, c) {
      const cuentas = c.oraciones.map(function (o) { return tokens(o).length; });
      const media = cuentas.length ? redondear(cuentas.reduce(function (a, b) { return a + b; }, 0) / cuentas.length, 1) : 0;
      return [media <= r.cumple ? 'cumple' : media <= r.parcial ? 'parcial' : 'falta', [], media];
    },
    duracion: function (r, c) {
      const s = c.segundos;
      let estado;
      if (r.min <= s && s <= r.max) estado = 'cumple';
      else if (r.min - r.margen <= s && s <= r.max + r.margen) estado = 'parcial';
      else estado = 'falta';
      return [estado, [], s];
    },
    longitud: function (r, c) {
      const n = c.toks.length;
      return [n <= r.cumple ? 'cumple' : n <= r.parcial ? 'parcial' : 'falta', [], n];
    },
    recordatorio: function () { return ['info', [], null]; },
    rsa_cantidad: function (r, c) {
      const n = c[r.campo].length;
      let estado;
      if (n < r.minimo) estado = 'falta';
      else if (n > r.maximo) estado = 'alerta';
      else estado = n >= r.recomendado ? 'cumple' : 'parcial';
      return [estado, [], n];
    },
    rsa_largo: function (r, c) {
      if (!c.titulos.length && !c.descripciones.length) return ['sin-dato', [], null];
      const pasados = [];
      [['título', 'titulos'], ['descripción', 'descripciones']].forEach(function (par) {
        c[par[1]].forEach(function (linea, i) {
          if (largo(linea) > r[par[1]]) pasados.push(par[0] + ' ' + (i + 1) + ': ' + largo(linea) + ' caracteres');
        });
      });
      return [pasados.length ? 'falta' : 'cumple', pasados.slice(0, 8), pasados.length];
    },
    rsa_variedad: function (r, c) {
      if (!c.titulos.length) return ['sin-dato', [], null];
      const vistos = [], repetidos = [], primeras = new Map();
      c.titulos.forEach(function (titulo) {
        const toks = tokens(titulo), clave = toks.join(' ');
        if (vistos.indexOf(clave) >= 0) { if (repetidos.indexOf(titulo) < 0) repetidos.push(titulo); }
        else vistos.push(clave);
        if (toks.length) primeras.set(toks[0], (primeras.get(toks[0]) || 0) + 1);
      });
      if (repetidos.length) return ['falta', repetidos.slice(0, 8), repetidos.length];
      let comun = '', veces = 0;
      primeras.forEach(function (cuenta, palabra) { if (cuenta > veces) { comun = palabra; veces = cuenta; } });
      const total = c.titulos.length;
      if (total >= 4 && veces * 2 > total) return ['parcial', [comun], veces];
      return ['cumple', [], veces];
    },
    rsa_especifico: function (r, c) {
      const conNumero = c.titulos.filter(function (t) { return hayNumero(tokens(t), t); }).length;
      const accion = coincidencias(c.lex[r.accion], c.toks, ''), genericos = coincidencias(c.lex[r.genericos], c.toks, c.crudo);
      const puntos = (conNumero ? 1 : 0) + (accion.length ? 1 : 0) + (genericos.length ? 0 : 1);
      return [puntos === 3 ? 'cumple' : puntos === 2 ? 'parcial' : 'falta', genericos.slice(0, 6).map(function (g) { return 'frase de cajón: ' + g; }), puntos];
    },
    rsa_marca: function (r, c) {
      if (!c.marca.length) return ['sin-dato', [], null];
      const en = function (lista) { return lista.some(function (t) { return buscarSecuencia(tokens(t), c.marca) >= 0; }); };
      if (en(c.titulos)) return ['cumple', [], null];
      if (en(c.descripciones)) return ['parcial', [], null];
      return ['falta', [], null];
    }
  };

  function lineas(valor) {
    if (valor === undefined || valor === null) return [];
    if (typeof valor === 'string') valor = valor.split('\n');
    if (!Array.isArray(valor) || valor.some(function (v) { return typeof v !== 'string'; })) fallo('titulos y descripciones deben ser texto o lista de textos');
    const salida = valor.map(function (v) { return v.trim(); }).filter(Boolean);
    if (salida.length > 40 || salida.some(function (v) { return largo(v) > 500; })) fallo('Demasiadas líneas o líneas demasiado largas');
    return salida;
  }

  function revisar(pieza) {
    const datos = D.reglas, canal = pieza.canal;
    if (typeof canal !== 'string' || !tiene(datos.canales, canal)) fallo('Canal desconocido');
    const marca = pieza.marca || '';
    if (typeof marca !== 'string' || largo(marca) > 80) fallo('marca debe ser texto de hasta 80 caracteres');
    let titulos = [], descripciones = [], texto;
    if (canal === 'busqueda') {
      titulos = lineas(pieza.titulos); descripciones = lineas(pieza.descripciones);
      texto = titulos.concat(descripciones).join('\n');
      if (!texto) fallo('Escribe al menos un título o una descripción');
    } else {
      texto = pieza.texto;
      if (typeof texto !== 'string' || !tokens(texto).length || largo(texto) > 20000) fallo('Escribe el texto de la pieza');
    }
    const toks = tokens(texto), segundos = Math.floor(toks.length / datos.palabras_por_segundo + 0.5);
    const c = { crudo: texto, toks: toks, crudas: crudas(texto), oraciones: oraciones(texto), marca: tokens(marca),
      titulos: titulos, descripciones: descripciones, lex: datos.lexicos, senales: datos.senales, segundos: segundos };
    const revisiones = [], resumen = {};
    Object.keys(datos.estados).forEach(function (e) { resumen[e] = 0; });
    datos.reglas.forEach(function (regla) {
      if (regla.canales.indexOf(canal) < 0) return;
      const res = TIPOS[regla.tipo](regla, c);
      const item = { id: regla.id, titulo: regla.titulo, estado: res[0], mensaje: regla.mensajes[res[0]], evidencia: res[1], fichas: regla.fichas, origen: regla.origen };
      if (res[2] !== null) item.valor = res[2];
      revisiones.push(item);
      resumen[res[0]] += 1;
    });
    resumen.aplicables = CONTABLES.reduce(function (a, e) { return a + resumen[e]; }, 0);
    const prioridades = [];
    ['alerta', 'falta', 'parcial'].forEach(function (e) { revisiones.forEach(function (r) { if (r.estado === e) prioridades.push(r.id); }); });
    const salida = { canal: canal, canal_nombre: datos.canales[canal], palabras: toks.length, resumen: resumen,
      prioridades: prioridades.slice(0, 3), revisiones: revisiones, nota: datos.nota };
    if (canal !== 'busqueda') salida.segundos = segundos;
    return salida;
  }

  const PUNTOS = 400, ANCHO = 10.0, EPS = 1e-12;
  const A = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
  const B = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01];
  const C = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
  const E = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00];

  function normalInversa(p) {
    if (!(p > 0 && p < 1)) fallo('La probabilidad debe estar entre 0 y 1');
    let q;
    if (p < 0.02425) {
      q = Math.sqrt(-2 * Math.log(p));
      return ((((((C[0] * q + C[1]) * q + C[2]) * q + C[3]) * q + C[4]) * q + C[5]) / ((((E[0] * q + E[1]) * q + E[2]) * q + E[3]) * q + 1));
    }
    if (p > 1 - 0.02425) {
      q = Math.sqrt(-2 * Math.log(1 - p));
      return -((((((C[0] * q + C[1]) * q + C[2]) * q + C[3]) * q + C[4]) * q + C[5]) / ((((E[0] * q + E[1]) * q + E[2]) * q + E[3]) * q + 1));
    }
    q = p - 0.5;
    const r = q * q;
    return ((((((A[0] * r + A[1]) * r + A[2]) * r + A[3]) * r + A[4]) * r + A[5]) * q / (((((B[0] * r + B[1]) * r + B[2]) * r + B[3]) * r + B[4]) * r + 1));
  }

  function probabilidades(parametros) {
    const puntos = [];
    parametros.forEach(function (ab) {
      const a = ab[0], b = ab[1], media = a / (a + b), desviacion = Math.sqrt(a * b / ((a + b) * (a + b) * (a + b + 1)));
      const bajo = Math.max(EPS, media - ANCHO * desviacion), alto = Math.min(1 - EPS, media + ANCHO * desviacion);
      for (let t = 0; t < PUNTOS; t++) puntos.push(bajo + (alto - bajo) * t / (PUNTOS - 1));
    });
    puntos.sort(function (x, y) { return x - y; });
    const malla = [puntos[0]];
    for (let i = 1; i < puntos.length; i++) if (puntos[i] > malla[malla.length - 1]) malla.push(puntos[i]);
    const curvas = parametros.map(function (ab) {
      const a = ab[0], b = ab[1];
      const logs = malla.map(function (x) { return (a - 1) * Math.log(x) + (b - 1) * Math.log(1 - x); });
      let tope = -Infinity;
      logs.forEach(function (v) { if (v > tope) tope = v; });
      const densidad = logs.map(function (v) { return Math.exp(v - tope); }), acumulada = [0];
      for (let k = 1; k < malla.length; k++) acumulada.push(acumulada[k - 1] + (densidad[k - 1] + densidad[k]) / 2 * (malla[k] - malla[k - 1]));
      const total = acumulada[acumulada.length - 1];
      return [densidad.map(function (d) { return d / total; }), acumulada.map(function (v) { return v / total; })];
    });
    const cuantil = function (acumulada, q) {
      for (let k = 1; k < malla.length; k++) {
        if (acumulada[k] >= q) {
          const tramo = acumulada[k] - acumulada[k - 1], parte = tramo > 0 ? (q - acumulada[k - 1]) / tramo : 0;
          return malla[k - 1] + parte * (malla[k] - malla[k - 1]);
        }
      }
      return malla[malla.length - 1];
    };
    const crudasP = [], intervalos = [];
    curvas.forEach(function (curva, i) {
      const valores = malla.map(function (_, k) {
        let v = curva[0][k];
        curvas.forEach(function (otra, j) { if (j !== i) v *= otra[1][k]; });
        return v;
      });
      let suma = 0;
      for (let k = 1; k < malla.length; k++) suma += (valores[k - 1] + valores[k]) / 2 * (malla[k] - malla[k - 1]);
      crudasP.push(suma);
      intervalos.push([cuantil(curva[1], 0.025), cuantil(curva[1], 0.975)]);
    });
    const total = crudasP.reduce(function (x, y) { return x + y; }, 0);
    return [crudasP.map(function (v) { return v / total; }), intervalos];
  }

  function entero(v, nombre, minimo, maximo) {
    if (!Number.isInteger(v) || v < minimo || v > maximo) fallo(nombre + ' debe ser un entero entre ' + minimo + ' y ' + maximo);
    return v;
  }
  function fraccion(v, nombre, minimo, maximo) {
    if (typeof v !== 'number' || !isFinite(v) || v < minimo || v > maximo) fallo(nombre + ' debe estar entre ' + minimo + ' y ' + maximo);
    return v;
  }

  function comparar(solicitud) {
    const textos = D.plan.pronostico, variantes = solicitud.variantes;
    if (!Array.isArray(variantes) || variantes.length < 2 || variantes.length > 6) fallo('Se comparan de 2 a 6 variantes');
    const umbral = fraccion(tiene(solicitud, 'umbral') ? solicitud.umbral : textos.umbral, 'umbral', 0.8, 0.999);
    const minimo = entero(tiene(solicitud, 'minimo') ? solicitud.minimo : textos.minimo, 'minimo', 1, 1e9);
    const nombres = [], parametros = [];
    variantes.forEach(function (v) {
      if (typeof v.nombre !== 'string' || !v.nombre.trim() || largo(v.nombre) > 40 || nombres.indexOf(v.nombre) >= 0) fallo('Cada variante necesita un nombre único de hasta 40 caracteres');
      const total = entero(v.total, 'total', 0, 1e9), exitos = entero(v.exitos, 'exitos', 0, total);
      nombres.push(v.nombre);
      parametros.push([1 + exitos, 1 + total - exitos]);
    });
    const res = probabilidades(parametros), probas = res[0], intervalos = res[1];
    let mejor = 0;
    const filas = variantes.map(function (v, i) {
      if (probas[i] > probas[mejor]) mejor = i;
      return { nombre: v.nombre, exitos: v.exitos, total: v.total, tasa: v.total ? redondear(v.exitos / v.total, 5) : null,
        intervalo: [redondear(intervalos[i][0], 5), redondear(intervalos[i][1], 5)], probabilidad_mejor: redondear(probas[i], 4) };
    });
    const medias = parametros.map(function (ab) { return ab[0] / (ab[0] + ab[1]); });
    let segunda = -Infinity;
    medias.forEach(function (m, i) { if (i !== mejor && m > segunda) segunda = m; });
    const p = probas[mejor];
    let decision;
    if (variantes.some(function (v) { return v.total < minimo; })) decision = 'faltan-datos';
    else if (p >= umbral) decision = 'ganadora';
    else if (p >= textos.ventaja) decision = 'ventaja';
    else decision = 'sin-diferencia';
    const pct = Math.floor(p * 100 + 0.5);
    const mensaje = textos.mensajes[decision].replace('{mejor}', nombres[mejor]).replace('{p}', pct >= 100 ? 'más de 99' : String(pct)).replace('{minimo}', String(minimo));
    return { variantes: filas, mejor: nombres[mejor], probabilidad: redondear(p, 4), mejora_relativa: redondear((medias[mejor] - segunda) / segunda, 4),
      decision: decision, mensaje: mensaje, umbral: umbral, minimo: minimo, nota: textos.nota };
  }

  function muestra(solicitud) {
    const p1 = fraccion(solicitud.tasa_base, 'tasa_base', 0.0001, 0.9), mejora = fraccion(solicitud.mejora_relativa, 'mejora_relativa', 0.01, 10);
    const potencia = fraccion(tiene(solicitud, 'potencia') ? solicitud.potencia : 0.8, 'potencia', 0.5, 0.99);
    const confianza = fraccion(tiene(solicitud, 'confianza') ? solicitud.confianza : 0.95, 'confianza', 0.8, 0.99);
    const p2 = p1 * (1 + mejora);
    if (p2 >= 1) fallo('La tasa objetivo no puede llegar a 100 por ciento');
    const za = normalInversa(1 - (1 - confianza) / 2), zb = normalInversa(potencia), media = (p1 + p2) / 2;
    const n = Math.ceil(Math.pow(za * Math.sqrt(2 * media * (1 - media)) + zb * Math.sqrt(p1 * (1 - p1) + p2 * (1 - p2)), 2) / ((p2 - p1) * (p2 - p1)));
    const mensaje = D.plan.pronostico.muestra.replace('{p1}', porcentaje(p1)).replace('{p2}', porcentaje(p2)).replace('{n}', String(n));
    return { por_variante: n, total: 2 * n, tasa_base: p1, tasa_objetivo: redondear(p2, 5), potencia: potencia, confianza: confianza, mensaje: mensaje };
  }

  function secuencia(pilares, cantidad) {
    const actual = pilares.map(function () { return 0; }), suma = pilares.reduce(function (a, p) { return a + p.peso; }, 0), salida = [];
    for (let n = 0; n < cantidad; n++) {
      let mejor = 0;
      pilares.forEach(function (p, j) { actual[j] += p.peso; if (actual[j] > actual[mejor]) mejor = j; });
      actual[mejor] -= suma;
      salida.push(pilares[mejor].id);
    }
    return salida;
  }

  function planear(solicitud) {
    const datos = D.plan;
    const objetivo = typeof solicitud.objetivo === 'string' && tiene(datos.objetivos, solicitud.objetivo) ? datos.objetivos[solicitud.objetivo] : null;
    if (!objetivo) fallo('Objetivo desconocido');
    const pedidos = solicitud.canales;
    if (!Array.isArray(pedidos) || !pedidos.length || pedidos.some(function (c) { return typeof c !== 'string' || !tiene(datos.canales, c); }) || new Set(pedidos).size !== pedidos.length) fallo('Elige al menos un canal');
    const canales = Object.keys(datos.canales).filter(function (c) { return pedidos.indexOf(c) >= 0; });
    const porSemana = entero(tiene(solicitud, 'piezas_por_semana') ? solicitud.piezas_por_semana : 3, 'piezas_por_semana', 1, 14);
    const semanas = entero(tiene(solicitud, 'semanas') ? solicitud.semanas : 4, 'semanas', 1, 12);
    const pauta = entero(tiene(solicitud, 'pauta_mensual') ? solicitud.pauta_mensual : 0, 'pauta_mensual', 0, 1e9);
    const giro = tiene(solicitud, 'giro') ? solicitud.giro : null;
    if (giro !== null && (typeof giro !== 'string' || largo(giro) > 80)) fallo('giro debe ser texto de hasta 80 caracteres');
    const total = porSemana * semanas, activacion = Math.floor(total * objetivo.activacion / 100 + 0.5);
    const contenido = canales.filter(function (c) { return datos.canales[c].tipo === 'contenido'; });
    const orden = secuencia(datos.pilares, total), calendario = [];
    let i = 0;
    if (contenido.length) {
      for (let s = 0; s < semanas; s++) {
        const piezas = [];
        for (let k = 0; k < porSemana; k++) {
          const pide = Math.floor((i + 1) * activacion / total) > Math.floor(i * activacion / total);
          piezas.push({ pilar: orden[i], proposito: pide ? 'activacion' : 'marca', canal: contenido[i % contenido.length] });
          i += 1;
        }
        const canal = datos.canales[piezas[0].canal];
        calendario.push({ semana: s + 1, piezas: piezas, experimento: { titulo: datos.experimento.titulo, canal: piezas[0].canal,
          descripcion: datos.experimento.descripcion.replace('{evento}', canal.evento).replace('{base}', canal.base), fichas: datos.experimento.fichas } });
      }
    }
    const salida = {
      objetivo: solicitud.objetivo, objetivo_nombre: objetivo.nombre,
      reparto: { marca: objetivo.marca, activacion: objetivo.activacion, origen: objetivo.origen, nota: objetivo.nota, fichas: datos.reparto_fichas },
      piezas: { total: total, marca: total - activacion, activacion: activacion, por_semana: porSemana, semanas: semanas },
      pilares: datos.pilares.map(function (p) { return { id: p.id, titulo: p.titulo, descripcion: p.descripcion, piezas: orden.filter(function (x) { return x === p.id; }).length, fichas: p.fichas }; }),
      calendario: calendario,
      metricas: canales.map(function (c) { const x = datos.canales[c]; return { canal: c, nombre: x.nombre, principal: x.evento + ' entre ' + x.base, otras: x.otras, fichas: x.fichas }; }),
      bases: datos.bases.filter(function (b) { return b.canales === 'todos' || b.canales.some(function (c) { return canales.indexOf(c) >= 0; }); }).map(function (b) { return { id: b.id, accion: b.accion, ficha: b.ficha }; }),
      advertencias: datos.advertencias
    };
    if (!contenido.length) salida.sin_contenido = datos.sin_contenido;
    if (giro) salida.giro = giro;
    if (pauta) {
      const prueba = Math.floor(pauta * datos.pauta.prueba / 100 + 0.5), marca = Math.floor((pauta - prueba) * objetivo.marca / 100 + 0.5);
      salida.pauta = { mensual: pauta, prueba: prueba, marca: marca, activacion: pauta - prueba - marca, nota: datos.pauta.nota };
    } else salida.pauta = { mensual: 0, nota: datos.pauta.organico };
    if (tiene(solicitud, 'tasa_base')) salida.muestra = muestra({ tasa_base: solicitud.tasa_base, mejora_relativa: tiene(solicitud, 'mejora_relativa') ? solicitud.mejora_relativa : 0.5 });
    return salida;
  }

  function resumenFicha(item, puntos) {
    const salida = { id: item.id, tema: item.tema, titulo: item.titulo, principio: item.principio, nivel: item.nivel, limites: item.limites,
      fuentes: item.fuentes.map(function (f) { return f.url; }) };
    if (puntos !== undefined) salida.puntos = puntos;
    return salida;
  }

  function buscar(consulta, tema, limite) {
    const datos = D.conocimiento;
    if (limite === undefined || limite === null) limite = 10;
    if (tema !== undefined && tema !== null && !tiene(datos.temas, tema)) fallo('Tema desconocido');
    const candidatas = datos.fichas.filter(function (f) { return tema === undefined || tema === null || f.tema === tema; });
    const claves = tokens(consulta || '').filter(function (t) { return t.length >= 3 && VACIAS.indexOf(t) < 0; });
    if (!claves.length) return candidatas.slice(0, limite).map(function (f) { return resumenFicha(f); });
    const puntuadas = [];
    candidatas.forEach(function (item, orden) {
      const campos = [[3, item.titulo], [2, item.principio], [1, item.aplicar.join(' ')], [1, item.medir], [1, datos.temas[item.tema]]];
      let puntos = 0;
      claves.forEach(function (clave) {
        const raizC = clave.slice(0, Math.max(4, clave.length - 2));
        campos.forEach(function (par) { if (tokens(par[1]).some(function (t) { return t.indexOf(raizC) === 0; })) puntos += par[0]; });
      });
      if (puntos) puntuadas.push([puntos, orden, item]);
    });
    puntuadas.sort(function (x, y) { return y[0] - x[0] || x[1] - y[1]; });
    return puntuadas.slice(0, limite).map(function (fila) { return resumenFicha(fila[2], fila[0]); });
  }

  function ficha(id) {
    const hallada = D.conocimiento.fichas.filter(function (f) { return f.id === id; })[0];
    if (!hallada) fallo('Ficha desconocida');
    return hallada;
  }

  /* Juez con citas verificadas (gemelo de juez.py) */
  const SEMANTICOS = ['cumple', 'parcial', 'falta'];
  function lineasLimpias(v) {
    if (v === undefined || v === null) return [];
    v = typeof v === 'string' ? v.split('\n') : v;
    return v.map(function (x) { return x.trim(); }).filter(Boolean);
  }
  function normal(pieza) {
    const base = revisar(pieza), salida = Object.assign({}, pieza);
    if (pieza.canal === 'busqueda') { salida._titulos = lineasLimpias(pieza.titulos); salida._descripciones = lineasLimpias(pieza.descripciones); }
    return [base, salida];
  }
  function textoPieza(p) { return p.canal === 'busqueda' ? p._titulos.concat(p._descripciones).join('\n') : p.texto; }
  function bloquePieza(p) {
    const lineas = ['Tipo de pieza: ' + D.reglas.canales[p.canal]];
    if (p.marca) lineas.push('Marca: ' + p.marca);
    lineas.push('<<<PIEZA');
    if (p.canal === 'busqueda') {
      lineas.push('TÍTULOS:'); p._titulos.forEach(function (t) { lineas.push('- ' + t); });
      lineas.push('DESCRIPCIONES:'); p._descripciones.forEach(function (d) { lineas.push('- ' + d); });
    } else lineas.push(p.texto.trim());
    lineas.push('PIEZA>>>');
    return lineas.join('\n');
  }
  function rubrica(pieza) {
    const r0 = normal(pieza), base = r0[0], p = r0[1], j = D.juez;
    const reglas = base.revisiones.filter(function (r) { return tiene(j.preguntas, r.id) && r.estado !== 'sin-dato'; })
      .map(function (r) { return { id: r.id, titulo: r.titulo, pregunta: j.preguntas[r.id] }; });
    const atributos = {};
    if (p.canal !== 'busqueda') Object.keys(j.atributos).forEach(function (d) { if (j.atributos[d].auto) atributos[d] = Object.keys(j.atributos[d].valores); });
    const ejemplo = '{"id": "<id de la regla>", "estado": "cumple|parcial|falta", "citas": ["frase exacta de la pieza"], "razon": "una frase"}';
    let formato = '{"reglas": [' + ejemplo + '], "promesas": [{"cita": "frase exacta", "razon": "una frase"}]';
    const dims = Object.keys(atributos);
    if (dims.length) formato += ', "atributos": {' + dims.map(function (d) { return '"' + d + '": "' + atributos[d].join('|') + '"'; }).join(', ') + '}';
    formato += '}';
    let partes = j.instrucciones_juez.slice().concat(['', 'REGLAS:']);
    partes = partes.concat(reglas.map(function (r) { return '- ' + r.id + ': ' + r.pregunta; }));
    partes = partes.concat(['', 'PROMESAS: ' + j.promesas]);
    if (dims.length) {
      partes = partes.concat(['', 'ATRIBUTOS: clasifica la pieza con un valor de cada lista.']);
      partes = partes.concat(dims.map(function (d) { return '- ' + d + ': ' + atributos[d].join(', '); }));
    }
    partes = partes.concat(['', bloquePieza(p), '', 'Responde solo con JSON válido, sin texto antes ni después, con esta forma:', formato]);
    return { canal: p.canal, reglas: reglas, atributos: atributos, formato: formato, prompt: partes.join('\n'), nota: j.nota };
  }
  function citaValida(cita, toks) {
    const c = D.juez.cita;
    if (typeof cita !== 'string') return false;
    const t = tokens(cita);
    if (!t.length || t.length > c.max_palabras) return false;
    if (t.length < c.min_palabras && !(t.length === 1 && t[0].length >= c.min_letras_una)) return false;
    return buscarSecuencia(toks, t) >= 0;
  }
  function citasDe(valor, toks, maximo) {
    if (!Array.isArray(valor)) return [];
    const buenas = [];
    valor.slice(0, maximo).forEach(function (cita) { if (citaValida(cita, toks) && buenas.indexOf(cita.trim()) < 0) buenas.push(cita.trim()); });
    return buenas;
  }
  function verificar(pieza, veredicto) {
    if (!veredicto || typeof veredicto !== 'object' || Array.isArray(veredicto)) fallo('veredicto debe ser un objeto JSON');
    const r0 = normal(pieza), base = r0[0], p = r0[1], j = D.juez;
    const reglasPorId = {};
    D.reglas.reglas.forEach(function (r) { reglasPorId[r.id] = r; });
    const toks = tokens(textoPieza(p)), maximo = j.cita.max_citas, maxRazon = j.cita.max_razon;
    const entradas = {};
    let ignoradas = 0;
    (Array.isArray(veredicto.reglas) ? veredicto.reglas : []).slice(0, 60).forEach(function (item) {
      if (!item || typeof item !== 'object' || typeof item.id !== 'string' || tiene(entradas, item.id) || !tiene(j.preguntas, item.id) || SEMANTICOS.indexOf(item.estado) < 0) { ignoradas += 1; return; }
      entradas[item.id] = item;
    });
    const promesas = [];
    let promesasMalas = 0;
    (Array.isArray(veredicto.promesas) ? veredicto.promesas : []).slice(0, 10).forEach(function (x) {
      const cita = x && typeof x === 'object' && !Array.isArray(x) ? x.cita : undefined;
      if (citaValida(cita, toks)) { if (promesas.indexOf(cita.trim()) < 0) promesas.push(cita.trim()); } else promesasMalas += 1;
    });
    let aceptadas = 0, rechazadas = 0;
    const desacuerdos = [];
    const revisiones = base.revisiones.map(function (r) {
      const item = Object.assign({}, r, { lexico: r.estado, fuente: 'codigo', citas: [] });
      if (r.id === 'sin-promesas') {
        if (promesas.length) {
          item.estado = 'alerta'; item.citas = promesas.slice(0, maximo);
          if (r.estado !== 'alerta') { item.mensaje = j.mensajes['promesa-modelo']; item.fuente = 'modelo'; }
        }
      } else if (tiene(j.preguntas, r.id) && r.estado !== 'sin-dato') {
        const v = tiene(entradas, r.id) ? entradas[r.id] : null;
        item.fuente = 'lexico';
        if (v === null) item.rechazo = j.mensajes['sin-juicio'];
        else {
          const citas = citasDe(v.citas, toks, maximo);
          if (typeof v.razon === 'string' && v.razon.trim()) item.razon = Array.from(v.razon.trim()).slice(0, maxRazon).join('');
          if (v.estado === 'falta' || citas.length) {
            item.estado = v.estado; item.citas = v.estado !== 'falta' ? citas : [];
            item.mensaje = reglasPorId[r.id].mensajes[v.estado]; item.fuente = 'modelo'; aceptadas += 1;
          } else { item.rechazo = j.mensajes['sin-cita']; rechazadas += 1; }
        }
      }
      if (item.estado !== item.lexico) desacuerdos.push(r.id);
      return item;
    });
    const resumen = {};
    Object.keys(D.reglas.estados).forEach(function (e) { resumen[e] = 0; });
    revisiones.forEach(function (x) { resumen[x.estado] += 1; });
    resumen.aplicables = CONTABLES.reduce(function (a, e) { return a + resumen[e]; }, 0);
    const prioridades = [];
    ['alerta', 'falta', 'parcial'].forEach(function (e) { revisiones.forEach(function (x) { if (x.estado === e) prioridades.push(x.id); }); });
    const atributos = {};
    const crudos = veredicto.atributos;
    if (crudos && typeof crudos === 'object' && !Array.isArray(crudos) && p.canal !== 'busqueda') {
      Object.keys(j.atributos).forEach(function (d) {
        if (j.atributos[d].auto && typeof crudos[d] === 'string' && tiene(j.atributos[d].valores, crudos[d])) atributos[d] = crudos[d];
      });
    }
    return Object.assign({}, base, { modo: 'juez', revisiones: revisiones, resumen: resumen, prioridades: prioridades.slice(0, 3), atributos: atributos, nota: j.nota,
      verificacion: { aceptadas: aceptadas, rechazadas: rechazadas, ignoradas: ignoradas, promesas: promesas.length, promesas_rechazadas: promesasMalas, desacuerdos: desacuerdos } });
  }

  /* Escritor en bucle (gemelo de escritor.py) */
  const CAMPOS = { marca: 80, giro: 80, voz: 300, publico: 300 };
  const LISTAS = { ofertas: [10, 200], datos: [20, 200], prohibidas: [30, 40] };
  function validarPerfil(perfil) {
    if (perfil === undefined || perfil === null) return {};
    if (typeof perfil !== 'object' || Array.isArray(perfil)) fallo('perfil debe ser un objeto');
    const salida = {};
    Object.keys(perfil).forEach(function (k) {
      const v = perfil[k];
      if (tiene(CAMPOS, k)) {
        if (typeof v !== 'string' || largo(v) > CAMPOS[k]) fallo(k + ' debe ser texto de hasta ' + CAMPOS[k] + ' caracteres');
        if (v.trim()) salida[k] = v.trim();
      } else if (tiene(LISTAS, k)) {
        if (!Array.isArray(v) || v.length > LISTAS[k][0] || v.some(function (x) { return typeof x !== 'string' || largo(x) > LISTAS[k][1]; })) fallo(k + ' debe ser una lista de textos');
        const limpio = v.map(function (x) { return x.trim(); }).filter(Boolean);
        if (limpio.length) salida[k] = limpio;
      } else fallo('Campo de perfil desconocido: ' + k);
    });
    return salida;
  }
  function fallasPrevias(f) {
    if (f === undefined || f === null) return [];
    if (!Array.isArray(f) || f.length > 12 || f.some(function (x) { return typeof x !== 'string' || largo(x) > 400; })) fallo('fallas debe ser una lista de hasta 12 textos');
    return f.map(function (x) { return x.trim(); }).filter(Boolean);
  }
  function encargo(pieza, perfil, fallas) {
    const r0 = normal(pieza), base = r0[0], p = r0[1], j = D.juez;
    perfil = validarPerfil(perfil);
    const previas = fallasPrevias(fallas);
    const pendientes = [];
    ['alerta', 'falta', 'parcial'].forEach(function (e) { base.revisiones.forEach(function (r) { if (r.estado === e) pendientes.push(r); }); });
    const ids = [];
    pendientes.forEach(function (r) { r.fichas.forEach(function (f) { if (ids.indexOf(f) < 0) ids.push(f); }); });
    let partes = j.instrucciones_escritor.slice();
    if (Object.keys(perfil).length) {
      partes = partes.concat(['', 'PERFIL DEL NEGOCIO:']);
      const nombres = { marca: 'Marca', giro: 'Giro', voz: 'Voz de marca', publico: 'Público', ofertas: 'Ofertas reales', datos: 'Datos comprobables', prohibidas: 'Palabras prohibidas' };
      ['marca', 'giro', 'voz', 'publico', 'ofertas', 'datos', 'prohibidas'].forEach(function (k) {
        if (tiene(perfil, k)) partes.push(nombres[k] + ': ' + (Array.isArray(perfil[k]) ? perfil[k].join('; ') : perfil[k]));
      });
    }
    if (previas.length) partes = partes.concat(['', 'EL BORRADOR ANTERIOR FALLÓ POR ESTO, CORRÍGELO PRIMERO:']).concat(previas.map(function (f) { return '- ' + f; }));
    if (pendientes.length) partes = partes.concat(['', 'QUÉ MEJORAR, EN ESTE ORDEN:']).concat(pendientes.map(function (r) { return '- ' + r.titulo + ': ' + r.mensaje; }));
    if (ids.length) {
      partes = partes.concat(['', 'PRINCIPIOS QUE DEBE RESPETAR:']);
      ids.slice(0, 6).forEach(function (id) { const f = ficha(id); partes.push('- ' + f.titulo + '. ' + f.principio); });
    }
    let formato;
    if (p.canal === 'busqueda') {
      partes = partes.concat(['', 'LÍMITES: de 8 a 15 títulos de máximo 30 caracteres cada uno; de 2 a 4 descripciones de máximo 90 caracteres. Cada título con una idea distinta. La marca en al menos un título.']);
      formato = '{"titulos": ["..."], "descripciones": ["..."], "cambios": ["qué cambiaste y por qué, en una frase"]}';
    } else formato = '{"texto": "la pieza completa reescrita", "cambios": ["qué cambiaste y por qué, en una frase"]}';
    partes = partes.concat(['', bloquePieza(p), '', 'Responde solo con JSON válido, sin texto antes ni después, con esta forma:', formato]);
    return { canal: p.canal, prompt: partes.join('\n'), formato: formato, pendientes: pendientes.map(function (r) { return r.id; }), fichas: ids.slice(0, 6) };
  }
  function sinCorchetes(t) { return t.replace(/\[([^\]\n]{1,80})\]/gu, ' '); }
  function numerosDe(t) { return tokens(sinCorchetes(t)).filter(esNumero); }
  function validarBorrador(pieza, borrador, perfil) {
    const r0 = normal(pieza), antes = r0[0], p = r0[1], j = D.juez.mensajes;
    perfil = validarPerfil(perfil);
    const marca = p.marca || perfil.marca || '';
    const nueva = { canal: p.canal };
    if (marca) nueva.marca = marca;
    let forma = !!borrador && typeof borrador === 'object' && !Array.isArray(borrador);
    if (forma && p.canal === 'busqueda') {
      const t = borrador.titulos, d = borrador.descripciones;
      forma = Array.isArray(t) && Array.isArray(d) && t.concat(d).every(function (x) { return typeof x === 'string'; }) && t.length <= 40 && d.length <= 40;
      if (forma) { nueva.titulos = t; nueva.descripciones = d; }
    } else if (forma) {
      forma = typeof borrador.texto === 'string';
      if (forma) nueva.texto = borrador.texto;
    }
    let despues = null;
    if (forma) { try { despues = revisar(nueva); } catch (e) { despues = null; } }
    const resumenAntes = { cumple: antes.resumen.cumple, aplicables: antes.resumen.aplicables };
    if (despues === null) return { aprobado: false, fallas: [{ id: 'forma', mensaje: j['fallo-forma'] }], pendientes_dato: [], antes: resumenAntes, despues: null, revision: null };
    const np = normal(nueva)[1];
    const texto = p.canal === 'busqueda' ? np._titulos.concat(np._descripciones).join('\n') : nueva.texto;
    const estados = {};
    despues.revisiones.forEach(function (r) { estados[r.id] = r.estado; });
    const fallas = [];
    if (estados['sin-promesas'] === 'alerta') fallas.push({ id: 'promesa', mensaje: j['fallo-promesa'] });
    if (p.canal === 'busqueda' && (estados['rsa-largo'] === 'falta' || estados['rsa-titulos'] === 'falta' || estados['rsa-titulos'] === 'alerta' || estados['rsa-descripciones'] === 'falta' || estados['rsa-descripciones'] === 'alerta')) fallas.push({ id: 'limite', mensaje: j['fallo-limite'] });
    if (marca && (estados['marca-presente'] === 'falta' || estados['rsa-marca'] === 'falta')) fallas.push({ id: 'marca', mensaje: j['fallo-marca'] });
    const toks = tokens(texto);
    if (perfil.prohibidas) {
      const patrones = perfil.prohibidas.filter(function (x) { return tokens(x).length; }).map(function (x) { return tokens(x).join(' '); });
      const halladas = coincidencias(patrones, toks, '');
      if (halladas.length) fallas.push({ id: 'prohibida', mensaje: j['fallo-prohibida'].replace('{lista}', halladas.slice(0, 6).join(', ')) });
    }
    let fuente = [textoPieza(p)].concat(['marca', 'giro', 'voz', 'publico'].map(function (k) { return perfil[k] || ''; }));
    fuente = fuente.concat(perfil.ofertas || []).concat(perfil.datos || []);
    const conocidos = numerosDe(fuente.join('\n')), nuevos = [];
    numerosDe(texto).forEach(function (n) { if (conocidos.indexOf(n) < 0 && nuevos.indexOf(n) < 0) nuevos.push(n); });
    if (nuevos.length) fallas.push({ id: 'numero', mensaje: j['fallo-numero'].replace('{lista}', nuevos.slice(0, 6).join(', ')) });
    if (despues.resumen.cumple < antes.resumen.cumple) fallas.push({ id: 'empeora', mensaje: j['fallo-empeora'] });
    const pendientes = [];
    const re = /\[([^\]\n]{1,80})\]/gu;
    let m;
    while ((m = re.exec(texto)) !== null) { const v = m[1].trim(); if (v && pendientes.indexOf(v) < 0) pendientes.push(v); }
    return { aprobado: !fallas.length, fallas: fallas, pendientes_dato: pendientes.slice(0, 10), antes: resumenAntes,
      despues: { cumple: despues.resumen.cumple, aplicables: despues.resumen.aplicables }, revision: despues, mensaje: fallas.length ? null : j.aprobado };
  }

  /* Aprendizaje (gemelo de aprendizaje.py) */
  function phi(x) {
    const z = Math.abs(x) / Math.sqrt(2), t = 1 / (1 + 0.3275911 * z);
    const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-z * z);
    return 0.5 * (1 + (x >= 0 ? y : -y));
  }
  function pctTexto(prob) { const e = Math.floor(prob * 100 + 0.5); return e >= 100 ? 'más de 99' : String(e); }
  function validarPruebas(pruebas) {
    const vocab = D.juez.atributos;
    if (!Array.isArray(pruebas) || pruebas.length > 500) fallo('pruebas debe ser una lista de hasta 500');
    const vistos = [];
    pruebas.forEach(function (p) {
      if (!p || typeof p !== 'object' || typeof p.id !== 'string' || !p.id.length || largo(p.id) > 60 || vistos.indexOf(p.id) >= 0) fallo('Cada prueba necesita un id único de hasta 60 caracteres');
      vistos.push(p.id);
      if ((tiene(p, 'dataset') ? p.dataset : 'real') !== 'real' && p.dataset !== 'demo') fallo('dataset debe ser real o demo');
      if (tiene(p, 'cliente') && (typeof p.cliente !== 'string' || largo(p.cliente) > 80)) fallo('cliente debe ser texto de hasta 80 caracteres');
      const vs = p.variantes;
      if (!Array.isArray(vs) || vs.length < 2 || vs.length > 6) fallo('Cada prueba compara de 2 a 6 variantes');
      const nombres = [];
      vs.forEach(function (v) {
        if (!v || typeof v !== 'object' || typeof v.nombre !== 'string' || !v.nombre.trim() || largo(v.nombre) > 40 || nombres.indexOf(v.nombre) >= 0) fallo('Cada variante necesita un nombre único de hasta 40 caracteres');
        nombres.push(v.nombre);
        if (!Number.isInteger(v.total) || !Number.isInteger(v.exitos) || !(0 <= v.exitos && v.exitos <= v.total && v.total <= 1e9)) fallo('exitos y total deben ser enteros con 0 <= exitos <= total');
        const at = tiene(v, 'atributos') ? v.atributos : {};
        if (!at || typeof at !== 'object' || Array.isArray(at)) fallo('atributos debe ser un objeto');
        Object.keys(at).forEach(function (d) { if (!tiene(vocab, d) || !tiene(vocab[d].valores, at[d])) fallo('Atributo desconocido: ' + d); });
      });
    });
    return pruebas;
  }
  function atributo(v, d) { return v.atributos && tiene(v.atributos, d) ? v.atributos[d] : null; }
  function datosDe(pruebas, d, incluirDemo) {
    const salida = [];
    pruebas.forEach(function (p) {
      if ((p.dataset || 'real') === 'demo' && !incluirDemo) return;
      const vs = p.variantes.filter(function (v) { return v.total > 0; });
      if (vs.length < 2) return;
      const ys = vs.map(function (v) { return Math.log((v.exitos + 0.5) / (v.total - v.exitos + 0.5)); });
      const vv = vs.map(function (v) { return 1 / (v.exitos + 0.5) + 1 / (v.total - v.exitos + 0.5); });
      const k = vs.length, media = ys.reduce(function (a, b) { return a + b; }, 0) / ys.length, suma = vv.reduce(function (a, b) { return a + b; }, 0);
      const valores = [];
      vs.forEach(function (v) { const a = atributo(v, d); if (a !== null && valores.indexOf(a) < 0) valores.push(a); });
      if (valores.length < 2) return;
      vs.forEach(function (v, i) {
        const a = atributo(v, d);
        if (a !== null) salida.push([p.id, tiene(p, 'cliente') ? p.cliente : null, a, ys[i] - media, vv[i] - 2 * vv[i] / k + suma / (k * k)]);
      });
    });
    return salida;
  }
  function posterior(filas, mediaPrevia, varPrevia) {
    let precision = 1 / varPrevia, suma = mediaPrevia / varPrevia;
    filas.forEach(function (f) { precision += 1 / f[4]; });
    filas.forEach(function (f) { suma += f[3] / f[4]; });
    return [suma / precision, Math.sqrt(1 / precision)];
  }
  function resumenEfecto(media, sd, filas) {
    const ps = [];
    filas.forEach(function (f) { if (ps.indexOf(f[0]) < 0) ps.push(f[0]); });
    return { efecto: redondear(media, 4), sd: redondear(sd, 4), lift: redondear((Math.exp(media) - 1) * 100, 1), prob_arriba: redondear(phi(media / sd), 4), pruebas: ps.length, variantes: filas.length };
  }
  function aprender(solicitud) {
    if (!solicitud || typeof solicitud !== 'object') fallo('La solicitud debe ser un objeto');
    const pruebas = validarPruebas(solicitud.pruebas);
    const cliente = tiene(solicitud, 'cliente') ? solicitud.cliente : null;
    if (cliente !== null && (typeof cliente !== 'string' || largo(cliente) > 80)) fallo('cliente debe ser texto de hasta 80 caracteres');
    const incluirDemo = tiene(solicitud, 'incluir_demo') ? solicitud.incluir_demo : false;
    if (typeof incluirDemo !== 'boolean') fallo('incluir_demo debe ser booleano');
    const j = D.juez, cfg = j.aprendizaje, vocab = j.atributos, textos = j.mensajes;
    const dimensiones = {}, recomendaciones = [];
    Object.keys(vocab).forEach(function (d) {
      const info = vocab[d], filas = datosDe(pruebas, d, incluirDemo), valores = [];
      Object.keys(info.valores).forEach(function (valor) {
        const nombre = info.valores[valor], propias = filas.filter(function (f) { return f[2] === valor; });
        if (!propias.length) return;
        const g = posterior(propias, 0, cfg.tau * cfg.tau);
        const item = { valor: valor, nombre: nombre, global: resumenEfecto(g[0], g[1], propias), cliente: null };
        let nivel = item.global;
        if (cliente !== null) {
          const delCliente = propias.filter(function (f) { return f[1] === cliente; });
          if (delCliente.length) {
            const c = posterior(delCliente, g[0], cfg.tau_cliente * cfg.tau_cliente + g[1] * g[1]);
            item.cliente = resumenEfecto(c[0], c[1], delCliente);
            nivel = item.cliente;
          }
        }
        valores.push(item);
        const total = item.global.pruebas;
        if (total >= cfg.min_pruebas) {
          [['recomienda', nivel.prob_arriba], ['evita', 1 - nivel.prob_arriba]].forEach(function (par) {
            if (par[1] >= cfg.probabilidad) {
              const mensaje = textos[par[0]].replace('{valor}', nombre).replace('{dimension}', info.nombre.toLowerCase())
                .replace('{lift}', String(Math.abs(Math.floor(nivel.lift + 0.5)))).replace('{p}', pctTexto(par[1])).replace('{n}', String(total));
              recomendaciones.push({ tipo: par[0], dimension: d, valor: valor, probabilidad: redondear(par[1], 4), nivel: nivel === item.cliente ? 'cliente' : 'global', mensaje: mensaje });
            }
          });
        }
      });
      const ps = [];
      filas.forEach(function (f) { if (ps.indexOf(f[0]) < 0) ps.push(f[0]); });
      dimensiones[d] = { nombre: info.nombre, valores: valores, pruebas: ps.length };
    });
    recomendaciones.sort(function (a, b) { return b.probabilidad - a.probabilidad; });
    const usadas = pruebas.filter(function (p) { return incluirDemo || (p.dataset || 'real') !== 'demo'; }).length;
    return { dimensiones: dimensiones, recomendaciones: recomendaciones, pruebas_usadas: usadas, cliente: cliente,
      sin_datos: recomendaciones.length ? null : textos['falta-datos'],
      nota: 'Efecto estimado dentro de cada prueba, encogido hacia cero cuando hay pocos datos. Los datos demo no cuentan salvo que se pida.' };
  }

  /* Banco de evaluación (gemelo de banco.py) */
  const ESTADOS_BANCO = ['cumple', 'parcial', 'falta', 'alerta'];
  function kappa(pares) {
    const n = pares.length;
    if (!n) return null;
    const acuerdo = pares.filter(function (x) { return x[0] === x[1]; }).length / n;
    let esperado = 0;
    ESTADOS_BANCO.forEach(function (c) {
      esperado += (pares.filter(function (x) { return x[0] === c; }).length / n) * (pares.filter(function (x) { return x[1] === c; }).length / n);
    });
    return esperado >= 1 ? null : redondear((acuerdo - esperado) / (1 - esperado), 4);
  }
  function metricas(pares) {
    const n = pares.length;
    return { n: n, acuerdo: n ? redondear(pares.filter(function (x) { return x[0] === x[1]; }).length / n, 4) : null,
      acuerdo_cumple: n ? redondear(pares.filter(function (x) { return (x[0] === 'cumple') === (x[1] === 'cumple'); }).length / n, 4) : null, kappa: kappa(pares) };
  }
  function medir(solicitud) {
    if (!solicitud || typeof solicitud !== 'object') fallo('La solicitud debe ser un objeto');
    const items = solicitud.items;
    if (!Array.isArray(items) || !items.length || items.length > 1000) fallo('El banco debe tener de 1 a 1000 piezas');
    const vistos = [];
    items.forEach(function (it) {
      if (!it || typeof it !== 'object' || typeof it.id !== 'string' || !it.id.length || largo(it.id) > 60 || vistos.indexOf(it.id) >= 0) fallo('Cada pieza del banco necesita un id único');
      vistos.push(it.id);
      const et = it.etiquetas;
      if (!et || typeof et !== 'object' || Array.isArray(et) || !Object.keys(et).length || Object.keys(et).some(function (k) { return ESTADOS_BANCO.indexOf(et[k]) < 0; })) fallo('etiquetas inválidas');
      if (['humano', 'claude-semilla', 'modelo'].indexOf(it.etiquetador) < 0) fallo('etiquetador inválido');
    });
    const resultados = tiene(solicitud, 'resultados') ? solicitud.resultados : {};
    if (!resultados || typeof resultados !== 'object' || Array.isArray(resultados)) fallo('resultados debe ser un objeto');
    const porRegla = {}, todos = [], diferencias = [], etiquetadores = {}, fuentes = { lexico: 0, externo: 0 };
    items.forEach(function (it) {
      etiquetadores[it.etiquetador] = (etiquetadores[it.etiquetador] || 0) + 1;
      let revisiones;
      if (tiene(resultados, it.id) && resultados[it.id] !== null && resultados[it.id] !== undefined) {
        if (typeof resultados[it.id] !== 'object' || !Array.isArray(resultados[it.id].revisiones)) fallo('Cada resultado debe traer revisiones');
        revisiones = resultados[it.id].revisiones; fuentes.externo += 1;
      } else {
        const pieza = {};
        ['canal', 'texto', 'marca', 'titulos', 'descripciones'].forEach(function (k) { if (tiene(it, k)) pieza[k] = it[k]; });
        revisiones = revisar(pieza).revisiones; fuentes.lexico += 1;
      }
      const sistema = {};
      revisiones.forEach(function (r) { if (r && typeof r === 'object') sistema[r.id] = r.estado; });
      Object.keys(it.etiquetas).sort().forEach(function (regla) {
        const humano = it.etiquetas[regla];
        if (ESTADOS_BANCO.indexOf(sistema[regla]) < 0) return;
        const par = [humano, sistema[regla]];
        (porRegla[regla] = porRegla[regla] || []).push(par);
        todos.push(par);
        if (par[0] !== par[1] && diferencias.length < 50) diferencias.push({ id: it.id, regla: regla, etiqueta: humano, sistema: sistema[regla] });
      });
    });
    const reglas = {};
    Object.keys(porRegla).sort().forEach(function (r) { reglas[r] = metricas(porRegla[r]); });
    let noHumanas = 0;
    Object.keys(etiquetadores).forEach(function (k) { if (k !== 'humano') noHumanas += etiquetadores[k]; });
    return { global: metricas(todos), reglas: reglas, diferencias: diferencias, etiquetadores: etiquetadores, fuentes: fuentes,
      aviso: noHumanas ? 'Hay ' + noHumanas + ' piezas sin etiqueta humana: este acuerdo no mide calidad real.' : null };
  }

  const api = { usar: usar, revisar: revisar, comparar: comparar, muestra: muestra, planear: planear, buscar: buscar, ficha: ficha, porcentaje: porcentaje,
    rubrica: rubrica, verificar: verificar, encargo: encargo, validarBorrador: validarBorrador, validarPerfil: validarPerfil, aprender: aprender, medir: medir, phi: phi, tokens: tokens };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else raiz.Cerebro = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
