/* Interfaz del panel del cerebro. Solo dibuja; todo cálculo vive en cerebro.js. */
(function () {
  'use strict';
  const D = JSON.parse(document.getElementById('datos').textContent);
  const C = window.Cerebro;
  C.usar(D);
  const CLAVE = 'verdugo-cerebro';
  const $ = function (id) { return document.getElementById(id); };

  function h(etiqueta, props, hijos) {
    const nodo = document.createElement(etiqueta);
    Object.keys(props || {}).forEach(function (k) {
      if (k === 'clase') nodo.className = props[k];
      else if (k === 'texto') nodo.textContent = props[k];
      else if (k.slice(0, 2) === 'on') nodo.addEventListener(k.slice(2), props[k]);
      else if (props[k] !== null && props[k] !== undefined) nodo.setAttribute(k, props[k]);
    });
    (hijos || []).forEach(function (x) { if (x) nodo.appendChild(typeof x === 'string' ? document.createTextNode(x) : x); });
    return nodo;
  }
  function memoria() { try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) { return {}; } }
  function recordar(parte) { try { localStorage.setItem(CLAVE, JSON.stringify(Object.assign(memoria(), parte))); } catch (e) { /* sin almacenamiento */ } }
  const M = memoria();
  function ficha(id) { return C.ficha(id); }
  function pct(v) { return C.porcentaje(v) + ' %'; }

  function grupo(opciones, elegidas, multiple, alCambiar) {
    const caja = h('div', { clase: 'fichas' });
    Object.keys(opciones).forEach(function (id) {
      const b = h('button', { clase: 'ficha-b', type: 'button', 'aria-pressed': elegidas.indexOf(id) >= 0 ? 'true' : 'false', texto: opciones[id] });
      b.addEventListener('click', function () {
        if (multiple) b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
        else Array.prototype.forEach.call(caja.children, function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        alCambiar(valor());
      });
      b.dataset.id = id;
      caja.appendChild(b);
    });
    function valor() {
      const ids = Array.prototype.filter.call(caja.children, function (x) { return x.getAttribute('aria-pressed') === 'true'; }).map(function (x) { return x.dataset.id; });
      return multiple ? ids : ids[0];
    }
    caja.valor = valor;
    return caja;
  }
  function campo(rotulo, entrada) { return h('div', {}, [h('label', { texto: rotulo, for: entrada.id }), entrada]); }
  function enlacesFicha(ids) {
    return h('div', {}, ids.map(function (id) {
      return h('button', { clase: 'enlace', type: 'button', texto: ficha(id).titulo, onclick: function () { abrirFicha(id); } });
    }));
  }

  /* Hoja inferior */
  let ultimoFoco = null;
  function abrirHoja(hijos) {
    ultimoFoco = document.activeElement;
    const hoja = $('hoja');
    hoja.textContent = '';
    const cerrar = h('button', { clase: 'cerrar', type: 'button', texto: 'Cerrar', onclick: cerrarHoja });
    hoja.appendChild(cerrar);
    hijos.forEach(function (x) { if (x) hoja.appendChild(x); });
    $('velo').hidden = false;
    hoja.scrollTop = 0;
    cerrar.focus();
  }
  function cerrarHoja() { $('velo').hidden = true; if (ultimoFoco && ultimoFoco.focus) ultimoFoco.focus(); }
  $('velo').addEventListener('click', function (e) { if (e.target === $('velo')) cerrarHoja(); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !$('velo').hidden) cerrarHoja(); });

  function abrirFicha(id) {
    const f = ficha(id), con = D.conocimiento;
    abrirHoja([
      h('div', { clase: 'sello', texto: con.temas[f.tema] }),
      h('h3', { texto: f.titulo }),
      h('p', { texto: f.principio }),
      h('div', { clase: 'rotulo', texto: 'Cómo aplicarlo' }),
      h('ul', {}, f.aplicar.map(function (a) { return h('li', { texto: a }); })),
      h('div', { clase: 'rotulo', texto: 'Cómo medirlo' }), h('p', { texto: f.medir }),
      h('div', { clase: 'rotulo', texto: 'Hasta dónde llega' }), h('p', { texto: f.limites }),
      h('div', { clase: 'rotulo', texto: 'Tipo de evidencia' }), h('p', { texto: con.niveles[f.nivel] }),
      h('div', { clase: 'rotulo', texto: f.fuentes.length ? 'Fuentes' : 'Se apoya en' }),
      f.fuentes.length
        ? h('ul', {}, f.fuentes.map(function (s) { return h('li', {}, [h('a', { href: s.url, target: '_blank', rel: 'noopener noreferrer', texto: s.titulo }), ' · ' + s.autores + ', ' + s.anio]); }))
        : enlacesFicha(f.apoyo || [])
    ]);
  }
  function abrirCopia(titulo, texto) {
    const area = h('textarea', { clase: 'copia', readonly: 'readonly', 'aria-label': titulo });
    area.value = texto;
    const aviso = h('p', { clase: 'tenue', texto: '' });
    abrirHoja([h('h3', { texto: titulo }), area, h('button', { clase: 'accion', type: 'button', texto: 'Copiar', onclick: function () {
      area.focus(); area.select();
      const listo = function () { aviso.textContent = 'Copiado. Pégalo en Claude o ChatGPT.'; };
      const manual = function () { try { document.execCommand('copy'); listo(); } catch (e) { aviso.textContent = 'Mantén presionado el texto y elige copiar.'; } };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(listo, manual); else manual();
    } }), aviso]);
  }

  /* Revisar */
  function seccionRevisar() {
    const reglas = D.reglas, salida = h('div', { clase: 'resultado', hidden: 'hidden' }), aviso = h('p', { clase: 'aviso', role: 'status' });
    const marca = h('input', { type: 'text', id: 'r-marca', autocomplete: 'off', placeholder: 'Nombre del negocio', value: M.marca || '' });
    const texto = h('textarea', { id: 'r-texto', placeholder: 'Pega aquí el guion, el texto de la publicación o el mensaje.' });
    texto.value = M.texto || '';
    const titulos = h('textarea', { id: 'r-titulos', placeholder: 'Un título por línea, hasta 30 caracteres cada uno.' });
    titulos.value = M.titulos || '';
    const descripciones = h('textarea', { id: 'r-descripciones', placeholder: 'Una descripción por línea, hasta 90 caracteres.' });
    descripciones.value = M.descripciones || '';
    const cajaTexto = campo('Texto de la pieza', texto), cajaBusqueda = h('div', {}, [campo('Títulos', titulos), campo('Descripciones', descripciones)]);
    function alternar(canal) { cajaTexto.hidden = canal === 'busqueda'; cajaBusqueda.hidden = canal !== 'busqueda'; }
    const canal = grupo(reglas.canales, [M.canal && reglas.canales[M.canal] ? M.canal : 'video-corto'], false, alternar);
    alternar(canal.valor());
    function pieza() {
      const p = { canal: canal.valor(), marca: marca.value.trim() };
      if (p.canal === 'busqueda') { p.titulos = titulos.value; p.descripciones = descripciones.value; } else p.texto = texto.value;
      return p;
    }
    function revisar() {
      aviso.textContent = '';
      const p = pieza();
      recordar({ canal: p.canal, marca: marca.value, texto: texto.value, titulos: titulos.value, descripciones: descripciones.value });
      let r;
      try { r = C.revisar(p); } catch (e) { salida.hidden = true; aviso.textContent = e.message; return; }
      pintar(r, p);
      salida.hidden = false;
      salida.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    function pintar(r, p) {
      salida.textContent = '';
      salida.appendChild(h('div', { clase: 'cifra' }, [String(r.resumen.cumple), h('small', { texto: 'de ' + r.resumen.aplicables + ' puntos cumplidos' })]));
      salida.appendChild(h('p', { clase: 'tenue', texto: r.palabras + ' palabras' + (r.segundos !== undefined ? ' · cerca de ' + r.segundos + ' segundos al decirlo' : '') }));
      if (r.prioridades.length) {
        salida.appendChild(h('div', { clase: 'rotulo', texto: 'Empieza por aquí' }));
        salida.appendChild(h('p', { clase: 'mensaje', texto: r.prioridades.map(function (id) { return r.revisiones.filter(function (x) { return x.id === id; })[0].titulo; }).join(' · ') }));
      }
      salida.appendChild(h('ul', { clase: 'lista' }, r.revisiones.map(function (x) {
        return h('li', { clase: 'e-' + x.estado }, [
          h('div', { clase: 'estado' }, [h('span', { clase: 'punto' }), reglas.estados[x.estado]]),
          h('p', { clase: 'titulo-item', texto: x.titulo }),
          h('p', { clase: 'texto-item', texto: x.mensaje }),
          x.evidencia.length ? h('div', { clase: 'pistas' }, x.evidencia.map(function (e) { return h('span', { clase: 'pista', texto: e }); })) : null,
          x.fichas.length ? enlacesFicha(x.fichas) : null,
          x.origen === 'casa' ? h('p', { clase: 'tenue', texto: 'Regla de la casa, sin estudio detrás.' }) : null
        ]);
      })));
      salida.appendChild(h('p', { clase: 'nota', texto: r.nota }));
      salida.appendChild(h('button', { clase: 'accion segunda', type: 'button', texto: 'Instrucción para reescribirla', onclick: function () { abrirCopia('Instrucción lista para pegar', instruccion(r, p)); } }));
    }
    return [h('h2', { texto: 'Revisar una pieza' }),
      h('p', { clase: 'nota', texto: 'Pega el texto antes de grabar o pautar. El cerebro marca qué falta y con qué estudio se sostiene cada punto.' }),
      h('div', { clase: 'rotulo', texto: 'Tipo de pieza' }), canal, campo('Marca', marca), cajaTexto, cajaBusqueda,
      h('button', { clase: 'accion', type: 'button', texto: 'Revisar', onclick: revisar }), aviso, salida];
  }

  function instruccion(r, p) {
    const pendientes = r.revisiones.filter(function (x) { return ['alerta', 'falta', 'parcial'].indexOf(x.estado) >= 0; });
    const ids = [];
    pendientes.forEach(function (x) { x.fichas.forEach(function (id) { if (ids.indexOf(id) < 0) ids.push(id); }); });
    const cuerpo = p.canal === 'busqueda' ? 'TÍTULOS:\n' + p.titulos.trim() + '\n\nDESCRIPCIONES:\n' + p.descripciones.trim() : p.texto.trim();
    return ['Actúa como director creativo. Reescribe esta pieza para: ' + r.canal_nombre + '.',
      'No inventes datos ni prometas resultados. Si falta un dato real, deja un espacio marcado entre corchetes para que yo lo llene.',
      p.marca ? 'Marca: ' + p.marca : '', '', 'PIEZA:', cuerpo, '',
      pendientes.length ? 'QUÉ CORREGIR, EN ESTE ORDEN:' : 'La pieza cumple la lista. Propón tres arranques alternativos para probar.',
      pendientes.map(function (x) { return '- ' + x.titulo + ': ' + x.mensaje; }).join('\n'), '',
      ids.length ? 'PRINCIPIOS QUE DEBE RESPETAR:' : '',
      ids.slice(0, 8).map(function (id) { const f = ficha(id); return '- ' + f.titulo + '. ' + f.principio + ' Límite: ' + f.limites; }).join('\n'), '',
      p.canal === 'busqueda' ? 'Entrega 12 títulos de hasta 30 caracteres y 4 descripciones de hasta 90, con el conteo de caracteres de cada uno.' : 'Entrega tres versiones del arranque y una versión completa en frases cortas.'
    ].filter(function (linea, i, todas) { return linea !== '' || todas[i - 1] !== ''; }).join('\n');
  }

  /* Pronóstico */
  function seccionPronostico() {
    const filas = h('div'), salida = h('div', { clase: 'resultado', hidden: 'hidden' }), aviso = h('p', { clase: 'aviso', role: 'status' });
    const salidaMuestra = h('p', { clase: 'mensaje' }), avisoMuestra = h('p', { clase: 'aviso', role: 'status' });
    const iniciales = Array.isArray(M.variantes) && M.variantes.length >= 2 ? M.variantes : [{ nombre: 'A' }, { nombre: 'B' }];
    function numero(valor, marcador) { return h('input', { type: 'number', inputmode: 'numeric', min: '0', step: '1', placeholder: marcador, value: valor === undefined ? '' : valor }); }
    function agregar(v) {
      if (filas.children.length >= 6) return;
      const letra = String.fromCharCode(65 + filas.children.length);
      const nombre = h('input', { type: 'text', value: (v && v.nombre) || letra, 'aria-label': 'Nombre de la variante' });
      const exitos = numero(v && v.exitos, '0'), total = numero(v && v.total, '0');
      exitos.setAttribute('aria-label', 'Conducta contada'); total.setAttribute('aria-label', 'Alcance');
      filas.appendChild(h('div', { clase: 'fila' }, [h('div', { clase: 'nombre' }, [h('label', { texto: 'Variante' }), nombre]), h('div', {}, [h('label', { texto: 'Conducta' }), exitos]), h('div', {}, [h('label', { texto: 'Alcance' }), total])]));
    }
    iniciales.forEach(agregar);
    function leer() {
      return Array.prototype.map.call(filas.children, function (f) {
        const e = f.querySelectorAll('input');
        return { nombre: e[0].value.trim(), exitos: e[1].value === '' ? NaN : Number(e[1].value), total: e[2].value === '' ? NaN : Number(e[2].value) };
      });
    }
    function calcular() {
      aviso.textContent = '';
      const variantes = leer();
      recordar({ variantes: variantes.map(function (v) { return { nombre: v.nombre, exitos: isNaN(v.exitos) ? undefined : v.exitos, total: isNaN(v.total) ? undefined : v.total }; }) });
      let r;
      try { r = C.comparar({ variantes: variantes }); } catch (e) { salida.hidden = true; aviso.textContent = variantes.some(function (v) { return isNaN(v.exitos) || isNaN(v.total); }) ? 'Llena conducta y alcance de cada variante con números enteros.' : e.message; return; }
      salida.textContent = '';
      salida.appendChild(h('p', { clase: 'mensaje', texto: r.mensaje }));
      salida.appendChild(h('ul', { clase: 'lista' }, r.variantes.map(function (v) {
        return h('li', {}, [
          h('p', { clase: 'titulo-item', texto: v.nombre + ' · ' + pct(v.probabilidad_mejor) + ' de probabilidad de ser la mejor' }),
          h('p', { clase: 'texto-item', texto: v.exitos + ' de ' + v.total + (v.tasa === null ? '' : ' · tasa ' + pct(v.tasa)) + ' · rango creíble de ' + pct(v.intervalo[0]) + ' a ' + pct(v.intervalo[1]) }),
          h('div', { clase: 'barra' }, [h('i', { style: 'width:' + Math.round(v.probabilidad_mejor * 100) + '%' })])
        ]);
      })));
      salida.appendChild(h('p', { clase: 'nota', texto: r.nota }));
      salida.appendChild(enlacesFicha(['medir-conducta-temprana', 'neuro-opinion-no-escala', 'plataforma-tasas-no-conteos']));
      salida.hidden = false;
      salida.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    const base = h('input', { type: 'number', inputmode: 'decimal', min: '0.01', step: 'any', id: 'm-base', placeholder: '2', value: M.base || '' });
    const mejora = h('input', { type: 'number', inputmode: 'decimal', min: '1', step: 'any', id: 'm-mejora', placeholder: '50', value: M.mejora || '' });
    function alcance() {
      avisoMuestra.textContent = ''; salidaMuestra.textContent = '';
      recordar({ base: base.value, mejora: mejora.value });
      try { salidaMuestra.textContent = C.muestra({ tasa_base: Number(base.value) / 100, mejora_relativa: Number(mejora.value) / 100 }).mensaje; }
      catch (e) { avisoMuestra.textContent = 'Escribe la tasa actual y la mejora que buscas, en porcentaje.'; }
    }
    return [h('h2', { texto: 'Pronóstico con datos tempranos' }),
      h('p', { clase: 'nota', texto: 'Publica o pauta las variantes con poco alcance y cuenta una conducta: envíos, reproducciones completas, clics o mensajes. El cerebro calcula qué tan probable es que cada una sea la mejor.' }),
      filas,
      h('button', { clase: 'accion', type: 'button', texto: 'Calcular', onclick: calcular }),
      h('button', { clase: 'accion segunda', type: 'button', texto: 'Agregar variante', onclick: function () { agregar(); } }),
      aviso, salida,
      h('div', { clase: 'resultado' }, [h('h3', { texto: 'Cuánto alcance necesito' }),
        h('p', { clase: 'nota', texto: 'Antes de probar, revisa si tu alcance da para ver la diferencia.' }),
        h('div', { clase: 'par' }, [campo('Tasa actual, en %', base), campo('Mejora que buscas, en %', mejora)]),
        h('button', { clase: 'accion segunda', type: 'button', texto: 'Calcular alcance', onclick: alcance }), avisoMuestra, salidaMuestra])];
  }

  /* Plan */
  function seccionPlan() {
    const plan = D.plan, salida = h('div', { clase: 'resultado', hidden: 'hidden' }), aviso = h('p', { clase: 'aviso', role: 'status' });
    const nombres = function (objeto) { const o = {}; Object.keys(objeto).forEach(function (k) { o[k] = objeto[k].nombre; }); return o; };
    const objetivo = grupo(nombres(plan.objetivos), [M.objetivo && plan.objetivos[M.objetivo] ? M.objetivo : 'ambos'], false, function () {});
    const canales = grupo(nombres(plan.canales), Array.isArray(M.canales) ? M.canales : ['instagram', 'tiktok', 'whatsapp', 'google-maps'], true, function () {});
    const giro = h('input', { type: 'text', id: 'p-giro', placeholder: 'Por ejemplo, despacho de abogados', value: M.giro || '', maxlength: '80' });
    const piezas = h('input', { type: 'number', inputmode: 'numeric', id: 'p-piezas', min: '1', max: '14', value: M.piezas || '3' });
    const semanas = h('input', { type: 'number', inputmode: 'numeric', id: 'p-semanas', min: '1', max: '12', value: M.semanas || '4' });
    const pauta = h('input', { type: 'number', inputmode: 'numeric', id: 'p-pauta', min: '0', placeholder: '0', value: M.pauta || '' });
    function armar() {
      aviso.textContent = '';
      const s = { objetivo: objetivo.valor(), canales: canales.valor(), piezas_por_semana: Number(piezas.value), semanas: Number(semanas.value), pauta_mensual: Number(pauta.value || 0) };
      if (giro.value.trim()) s.giro = giro.value.trim();
      recordar({ objetivo: s.objetivo, canales: s.canales, giro: giro.value, piezas: piezas.value, semanas: semanas.value, pauta: pauta.value });
      let r;
      try { r = C.planear(s); } catch (e) { salida.hidden = true; aviso.textContent = e.message; return; }
      pintar(r);
      salida.hidden = false;
      salida.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    function bloque(titulo, hijos) { return h('div', {}, [h('div', { clase: 'rotulo', texto: titulo })].concat(hijos)); }
    function pintar(r) {
      const pilar = {}; r.pilares.forEach(function (p) { pilar[p.id] = p.titulo; });
      salida.textContent = '';
      salida.appendChild(h('h3', { texto: (r.giro ? r.giro + ' · ' : '') + r.objetivo_nombre }));
      salida.appendChild(h('p', { clase: 'mensaje', texto: r.reparto.marca + ' marca · ' + r.reparto.activacion + ' activación' }));
      salida.appendChild(h('div', { clase: 'barra' }, [h('i', { style: 'width:' + r.reparto.marca + '%' })]));
      salida.appendChild(h('p', { clase: 'texto-item', texto: r.reparto.nota }));
      salida.appendChild(enlacesFicha(r.reparto.fichas));
      salida.appendChild(bloque('Antes de publicar', [h('ul', { clase: 'lista' }, r.bases.map(function (b) { return h('li', {}, [h('p', { clase: 'texto-item', texto: b.accion }), enlacesFicha([b.ficha])]); }))]));
      salida.appendChild(bloque('Qué publicar', [h('ul', { clase: 'lista' }, r.pilares.map(function (p) {
        return h('li', {}, [h('p', { clase: 'titulo-item', texto: p.titulo + ' · ' + p.piezas + (p.piezas === 1 ? ' pieza' : ' piezas') }), h('p', { clase: 'texto-item', texto: p.descripcion }), enlacesFicha(p.fichas)]);
      }))]));
      if (r.sin_contenido) salida.appendChild(h('p', { clase: 'nota', texto: r.sin_contenido }));
      if (r.calendario.length) salida.appendChild(bloque('Calendario', r.calendario.map(function (s) {
        return h('div', { clase: 'semana' }, [h('p', { clase: 'titulo-item', texto: 'Semana ' + s.semana })].concat(s.piezas.map(function (p) {
          return h('p', { texto: pilar[p.pilar] + ' · ' + plan.canales[p.canal].nombre + ' · ' + plan.propositos[p.proposito] });
        }), [h('p', { clase: 'tenue', texto: 'Prueba de la semana: ' + s.experimento.descripcion })]));
      })));
      salida.appendChild(bloque('Qué medir', [h('ul', { clase: 'lista' }, r.metricas.map(function (m) {
        return h('li', {}, [h('p', { clase: 'titulo-item', texto: m.nombre }), h('p', { clase: 'texto-item', texto: 'Principal: ' + m.principal + '. También: ' + m.otras.join(', ') + '.' }), enlacesFicha(m.fichas)]);
      }))]));
      salida.appendChild(bloque('Pauta', [r.pauta.mensual ? h('p', { clase: 'texto-item', texto: 'De $' + r.pauta.mensual + ' al mes: $' + r.pauta.prueba + ' para pruebas, $' + r.pauta.marca + ' para marca y $' + r.pauta.activacion + ' para activación.' }) : null, h('p', { clase: 'tenue', texto: r.pauta.nota })]));
      salida.appendChild(bloque('Ten presente', r.advertencias.map(function (a) { return h('p', { clase: 'texto-item', texto: a.texto }); })));
      salida.appendChild(h('button', { clase: 'accion segunda', type: 'button', texto: 'Plan en texto', onclick: function () { abrirCopia('Plan listo para pegar', textoPlan(r, pilar)); } }));
    }
    function textoPlan(r, pilar) {
      const lineas = ['PLAN · ' + (r.giro ? r.giro + ' · ' : '') + r.objetivo_nombre, 'Reparto: ' + r.reparto.marca + ' marca, ' + r.reparto.activacion + ' activación. ' + r.reparto.nota, '', 'ANTES DE PUBLICAR'];
      r.bases.forEach(function (b) { lineas.push('- ' + b.accion); });
      r.calendario.forEach(function (s) {
        lineas.push('', 'SEMANA ' + s.semana);
        s.piezas.forEach(function (p) { lineas.push('- ' + pilar[p.pilar] + ' · ' + plan.canales[p.canal].nombre + ' · ' + plan.propositos[p.proposito]); });
        lineas.push('Prueba: ' + s.experimento.descripcion);
      });
      lineas.push('', 'QUÉ MEDIR');
      r.metricas.forEach(function (m) { lineas.push('- ' + m.nombre + ': ' + m.principal); });
      lineas.push('');
      r.advertencias.forEach(function (a) { lineas.push(a.texto); });
      return lineas.join('\n');
    }
    return [h('h2', { texto: 'Plan de contenido y medición' }),
      h('p', { clase: 'nota', texto: 'Arma un mes de trabajo con lo que dicen las fichas: qué dejar listo, qué publicar, qué probar y qué número mirar.' }),
      h('div', { clase: 'rotulo', texto: 'Objetivo' }), objetivo, h('div', { clase: 'rotulo', texto: 'Canales' }), canales, campo('Giro del negocio', giro),
      h('div', { clase: 'par' }, [campo('Piezas por semana', piezas), campo('Semanas', semanas)]), campo('Pauta mensual en pesos', pauta),
      h('button', { clase: 'accion', type: 'button', texto: 'Armar plan', onclick: armar }), aviso, salida];
  }

  /* Biblioteca */
  function seccionBiblioteca() {
    const con = D.conocimiento, lista = h('ul', { clase: 'lista' }), cuenta = h('p', { clase: 'tenue' });
    const buscar = h('input', { type: 'search', id: 'b-buscar', placeholder: 'Por ejemplo, envíos, arranque, reseñas', autocomplete: 'off' });
    let temaActual = null;
    const temas = h('div', { clase: 'fichas' });
    Object.keys(con.temas).forEach(function (id) {
      const b = h('button', { clase: 'ficha-b', type: 'button', 'aria-pressed': 'false', texto: con.temas[id] });
      b.addEventListener('click', function () {
        temaActual = temaActual === id ? null : id;
        Array.prototype.forEach.call(temas.children, function (x) { x.setAttribute('aria-pressed', x === b && temaActual ? 'true' : 'false'); });
        pintar();
      });
      temas.appendChild(b);
    });
    function pintar() {
      const hallazgos = C.buscar(buscar.value, temaActual, 50);
      lista.textContent = '';
      cuenta.textContent = hallazgos.length + (hallazgos.length === 1 ? ' ficha' : ' fichas');
      hallazgos.forEach(function (f) {
        lista.appendChild(h('li', {}, [h('div', { clase: 'estado', texto: con.temas[f.tema] }),
          h('button', { clase: 'enlace', type: 'button', style: 'font-size:17px;color:var(--texto);margin:0', texto: f.titulo, onclick: function () { abrirFicha(f.id); } }),
          h('p', { clase: 'tenue', texto: con.niveles[f.nivel] })]));
      });
    }
    buscar.addEventListener('input', pintar);
    pintar();
    return [h('h2', { texto: 'Biblioteca' }), h('p', { clase: 'nota', texto: con.aviso }), campo('Buscar', buscar), h('div', { clase: 'rotulo', texto: 'Tema' }), temas, cuenta, lista];
  }

  /* Armado */
  const PESTANAS = [['revisar', 'Revisar', seccionRevisar], ['pronostico', 'Pronóstico', seccionPronostico], ['plan', 'Plan', seccionPlan], ['biblioteca', 'Biblioteca', seccionBiblioteca]];
  const fuentes = {};
  D.conocimiento.fichas.forEach(function (f) { f.fuentes.forEach(function (s) { fuentes[s.url] = true; }); });
  $('bajada').textContent = 'Fichas con fuente, revisión de piezas, pronóstico con datos tempranos y plan. Aplica lo publicado sobre neuroforecasting, viralidad y efectividad; no promete resultados.';
  function mostrar(id) {
    PESTANAS.forEach(function (p) {
      $('s-' + p[0]).hidden = p[0] !== id;
      $('t-' + p[0]).setAttribute('aria-selected', p[0] === id ? 'true' : 'false');
    });
    recordar({ pestana: id });
  }
  PESTANAS.forEach(function (p) {
    $('pestanas').appendChild(h('button', { type: 'button', role: 'tab', id: 't-' + p[0], 'aria-controls': 's-' + p[0], texto: p[1], onclick: function () { mostrar(p[0]); window.scrollTo(0, $('pestanas').offsetTop); } }));
    $('contenido').appendChild(h('section', { id: 's-' + p[0], role: 'tabpanel', 'aria-labelledby': 't-' + p[0] }, p[2]()));
  });
  mostrar(PESTANAS.some(function (p) { return p[0] === M.pestana; }) ? M.pestana : 'revisar');
  $('pie').appendChild(h('p', { texto: D.conocimiento.fichas.length + ' fichas · ' + Object.keys(fuentes).length + ' fuentes · revisado el ' + D.conocimiento.revisado + ' · versión ' + D.version }));
  ['No mide actividad cerebral: aplica hallazgos publicados y pronostica con conducta temprana.', 'No predice viralidad ni ventas.', 'No envía mensajes ni inicia campañas. Lo que escribes se queda en este dispositivo.'].forEach(function (t) { $('pie').appendChild(h('p', { texto: t })); });
})();
