/* Interfaz del panel del cerebro. Solo dibuja y guarda; todo cálculo vive en cerebro.js.
   Con Claude disponible (capacidad sample), el modelo califica y escribe; el motor verifica.
   Clientes, pruebas, banco y rastro se guardan en el espacio privado del usuario (capacidad db)
   o, si no está disponible, solo en este dispositivo. */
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
      else if (props[k] !== null && props[k] !== undefined && props[k] !== false) nodo.setAttribute(k, props[k] === true ? '' : props[k]);
    });
    (hijos || []).forEach(function (x) { if (x) nodo.appendChild(typeof x === 'string' ? document.createTextNode(x) : x); });
    return nodo;
  }
  function vaciar(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function memoria() { try { return JSON.parse(localStorage.getItem(CLAVE)) || {}; } catch (e) { return {}; } }
  function recordar(parte) { try { localStorage.setItem(CLAVE, JSON.stringify(Object.assign(memoria(), parte))); } catch (e) { /* sin almacenamiento */ } }
  const M = memoria();
  function ficha(id) { return C.ficha(id); }
  function pct(v) { return C.porcentaje(v) + ' %'; }
  function probTexto(p) { const e = Math.round(p * 100); return e >= 100 ? 'más de 99 %' : e <= 0 ? 'menos de 1 %' : e + ' %'; }
  function nuevoId(prefijo) { return prefijo + '-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 7); }
  function lineas(t) { return t.split('\n').map(function (x) { return x.trim(); }).filter(Boolean); }
  function copiaProfunda(x) { return JSON.parse(JSON.stringify(x)); }

  /* Almacenamiento: espacio privado en la cuenta o este dispositivo */
  const Almacen = (function () {
    const LOCAL = 'verdugo-cerebro-docs';
    let col = null, modo = 'cargando';
    const oyentes = [];
    function leerLocal() { try { return JSON.parse(localStorage.getItem(LOCAL)) || {}; } catch (e) { return {}; } }
    function escribirLocal(d) { try { localStorage.setItem(LOCAL, JSON.stringify(d)); return true; } catch (e) { return false; } }
    const listo = (async function () {
      try {
        if (window.claude && typeof window.claude.use === 'function') {
          const res = await Promise.all([window.claude.use('db'), window.claude.use('user')]);
          if (res[0] && res[1]) {
            const id = await res[1].id();
            if (id) { col = res[0].collection('data/users/' + id); modo = 'cuenta'; }
          }
        }
      } catch (e) { col = null; }
      if (!col) modo = 'dispositivo';
      oyentes.forEach(function (f) { f(modo); });
      return modo;
    })();
    async function listar(tipo) {
      await listo;
      if (col) {
        const s = await col.where('tipo', '==', tipo).get();
        return s.docs.map(function (d) { return Object.assign(copiaProfunda(d.data()), { _id: d.id }); });
      }
      const d = leerLocal();
      return Object.keys(d).filter(function (k) { return d[k].tipo === tipo; }).map(function (k) { return Object.assign(copiaProfunda(d[k]), { _id: k }); });
    }
    async function guardar(id, doc) {
      await listo;
      const limpio = copiaProfunda(doc);
      delete limpio._id;
      if (col) { await col.doc(id).set(limpio); return; }
      const d = leerLocal();
      d[id] = limpio;
      if (!escribirLocal(d)) throw new Error('No se pudo guardar en este dispositivo.');
    }
    async function borrar(id) {
      await listo;
      if (col) { await col.doc(id).delete(); return; }
      const d = leerLocal();
      delete d[id];
      escribirLocal(d);
    }
    return { listo: listo, listar: listar, guardar: guardar, borrar: borrar, modo: function () { return modo; }, alCambiar: function (f) { oyentes.push(f); } };
  })();

  function errorGuardado(e) {
    const c = e && e.code;
    if (c === 'quota_exceeded') return 'Tu espacio está lleno: borra pruebas o piezas viejas del banco.';
    if (c === 'invalid_argument') return 'No se pudo guardar: tu acceso a este panel no permite escribir.';
    return 'No se pudo guardar. Intenta de nuevo en un momento.';
  }

  /* Claude: capacidad sample */
  let samplePromesa = null;
  function claude() {
    if (!samplePromesa) {
      samplePromesa = (async function () {
        try { return window.claude && typeof window.claude.use === 'function' ? await window.claude.use('sample') : null; } catch (e) { return null; }
      })();
    }
    return samplePromesa;
  }
  let claudeBloqueado = false;
  function extraerJSON(texto) {
    if (typeof texto !== 'string') return null;
    const a = texto.indexOf('{'), b = texto.lastIndexOf('}');
    if (a < 0 || b <= a) return null;
    try { return JSON.parse(texto.slice(a, b + 1)); } catch (e) { return null; }
  }
  async function preguntar(prompt) {
    const s = await claude();
    if (!s || claudeBloqueado) throw { code: 'not_granted' };
    try {
      return await s.json(prompt, { modelTier: 'default' });
    } catch (e) {
      if (e && e.code === 'not_granted') { claudeBloqueado = true; pintarDisponibilidad(); }
      const rescate = e && extraerJSON(e.text);
      if (rescate) return rescate;
      throw e;
    }
  }
  function mensajeClaude(e) {
    const c = e && e.code;
    if (c === 'not_granted') return 'Aquí no tengo permiso para preguntarle a Claude. Usa la opción a mano.';
    if (c === 'rate_limited') return 'Claude pidió una pausa. Intenta en un minuto.';
    return 'Claude no respondió con el formato pedido. Intenta de nuevo o usa la opción a mano.';
  }
  const disponibles = [];
  function pintarDisponibilidad() { disponibles.forEach(function (f) { f(); }); }
  let hayClaude = false;
  claude().then(function (s) { hayClaude = !!s; pintarDisponibilidad(); });

  /* Hoja inferior */
  let ultimoFoco = null;
  function abrirHoja(hijos) {
    ultimoFoco = document.activeElement;
    const hoja = vaciar($('hoja'));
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

  function enlacesFicha(ids) {
    return h('div', {}, ids.map(function (id) { return h('button', { clase: 'enlace', type: 'button', texto: ficha(id).titulo, onclick: function () { abrirFicha(id); } }); }));
  }
  function abrirFicha(id) {
    const f = ficha(id), con = D.conocimiento;
    abrirHoja([
      h('div', { clase: 'sello', texto: con.temas[f.tema] }), h('h3', { texto: f.titulo }), h('p', { texto: f.principio }),
      h('div', { clase: 'rotulo', texto: 'Cómo aplicarlo' }), h('ul', {}, f.aplicar.map(function (a) { return h('li', { texto: a }); })),
      h('div', { clase: 'rotulo', texto: 'Cómo medirlo' }), h('p', { texto: f.medir }),
      h('div', { clase: 'rotulo', texto: 'Hasta dónde llega' }), h('p', { texto: f.limites }),
      h('div', { clase: 'rotulo', texto: 'Tipo de evidencia' }), h('p', { texto: con.niveles[f.nivel] }),
      h('div', { clase: 'rotulo', texto: f.fuentes.length ? 'Fuentes' : 'Se apoya en' }),
      f.fuentes.length
        ? h('ul', {}, f.fuentes.map(function (s) { return h('li', {}, [h('a', { href: s.url, target: '_blank', rel: 'noopener noreferrer', texto: s.titulo }), ' · ' + s.autores + ', ' + s.anio]); }))
        : enlacesFicha(f.apoyo || [])
    ]);
  }
  function copiar(texto, aviso) {
    const listo = function () { aviso.textContent = 'Copiado.'; };
    const manual = function () { aviso.textContent = 'Mantén presionado el texto y elige copiar.'; };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(listo, manual); else manual();
  }
  function abrirCopia(titulo, texto, nota) {
    const area = h('textarea', { clase: 'copia', readonly: true, 'aria-label': titulo });
    area.value = texto;
    const aviso = h('p', { clase: 'tenue', texto: '' });
    abrirHoja([h('h3', { texto: titulo }), nota ? h('p', { texto: nota }) : null, area,
      h('button', { clase: 'accion', type: 'button', texto: 'Copiar', onclick: function () { area.select(); copiar(texto, aviso); } }), aviso]);
  }
  /* Flujo a mano: copiar la instrucción a Claude o ChatGPT y pegar la respuesta */
  function abrirManual(titulo, prompt, alPegar) {
    const area = h('textarea', { clase: 'copia', readonly: true, 'aria-label': 'Instrucción' });
    area.value = prompt;
    const respuesta = h('textarea', { clase: 'copia', 'aria-label': 'Respuesta del modelo', placeholder: 'Pega aquí la respuesta completa.' });
    const aviso = h('p', { clase: 'aviso', role: 'status' }), copiado = h('p', { clase: 'tenue' });
    abrirHoja([h('h3', { texto: titulo }),
      h('p', { texto: 'Copia esta instrucción, pégala en Claude o ChatGPT y trae aquí su respuesta. El panel verifica lo que conteste.' }),
      area, h('button', { clase: 'accion', type: 'button', texto: 'Copiar instrucción', onclick: function () { area.select(); copiar(prompt, copiado); } }), copiado,
      h('label', { texto: 'Respuesta' }), respuesta,
      h('button', { clase: 'accion', type: 'button', texto: 'Verificar respuesta', onclick: function () {
        const valor = extraerJSON(respuesta.value);
        if (!valor) { aviso.textContent = 'No encuentro un JSON en la respuesta. Pega el texto completo.'; return; }
        cerrarHoja();
        alPegar(valor);
      } }), aviso]);
  }

  /* Cliente activo */
  let clientes = [], activoId = M.cliente || '';
  function clienteActivo() { return clientes.filter(function (c) { return c._id === activoId; })[0] || null; }
  const alCambiarCliente = [];
  function pintarSelector() {
    const sel = vaciar($('cliente-activo'));
    sel.appendChild(h('option', { value: '', texto: Almacen.modo() === 'cargando' ? 'Cargando…' : 'Sin cliente' }));
    clientes.forEach(function (c) { sel.appendChild(h('option', { value: c._id, texto: c.nombre })); });
    if (!clienteActivo()) activoId = '';
    sel.value = activoId;
  }
  $('cliente-activo').addEventListener('change', function () {
    activoId = $('cliente-activo').value;
    recordar({ cliente: activoId });
    alCambiarCliente.forEach(function (f) { f(); });
  });
  async function cargarClientes() {
    try { clientes = await Almacen.listar('cliente'); } catch (e) { clientes = []; }
    clientes.sort(function (a, b) { return a.nombre.localeCompare(b.nombre, 'es'); });
    pintarSelector();
    alCambiarCliente.forEach(function (f) { f(); });
  }
  async function rastro(accion, datos) {
    const c = clienteActivo();
    if (!c) return;
    try { await Almacen.guardar(nuevoId('his'), Object.assign({ tipo: 'historial', cliente: c._id, accion: accion, fecha: new Date().toISOString() }, datos)); } catch (e) { /* el rastro no bloquea */ }
  }

  /* Pintado de una revisión */
  const FUENTES = { modelo: 'Claude, con cita verificada', lexico: 'Revisión por palabras', codigo: 'Regla fija' };
  function pintarRevision(caja, r) {
    vaciar(caja);
    caja.appendChild(h('div', { clase: 'cifra' }, [String(r.resumen.cumple), h('small', { texto: 'de ' + r.resumen.aplicables + ' puntos cumplidos' })]));
    caja.appendChild(h('p', { clase: 'tenue', texto: r.palabras + ' palabras' + (r.segundos !== undefined ? ' · cerca de ' + r.segundos + ' segundos al decirlo' : '') }));
    if (r.modo === 'juez') {
      const v = r.verificacion;
      caja.appendChild(h('p', { clase: 'linea-estado', texto: 'Calificó Claude. ' + v.aceptadas + (v.aceptadas === 1 ? ' juicio con prueba aceptado' : ' juicios con prueba aceptados') + (v.rechazadas ? ', ' + v.rechazadas + (v.rechazadas === 1 ? ' rechazado' : ' rechazados') + ' por citar algo que no está en el texto' : '') + '.' }));
      const at = Object.keys(r.atributos).map(function (d) { return D.juez.atributos[d].nombre + ': ' + D.juez.atributos[d].valores[r.atributos[d]]; });
      if (at.length) caja.appendChild(h('p', { clase: 'tenue', texto: at.join(' · ') }));
    } else caja.appendChild(h('p', { clase: 'linea-estado', texto: 'Revisión por palabras. Reconoce palabras, no entiende la idea.' }));
    if (r.prioridades.length) {
      caja.appendChild(h('div', { clase: 'rotulo', texto: 'Empieza por aquí' }));
      caja.appendChild(h('p', { clase: 'mensaje', texto: r.prioridades.map(function (id) { return r.revisiones.filter(function (x) { return x.id === id; })[0].titulo; }).join(' · ') }));
    }
    caja.appendChild(h('ul', { clase: 'lista' }, r.revisiones.map(function (x) {
      return h('li', { clase: 'e-' + x.estado }, [
        h('div', { clase: 'estado' }, [h('span', { clase: 'punto' }), D.reglas.estados[x.estado]]),
        h('p', { clase: 'titulo-item', texto: x.titulo }), h('p', { clase: 'texto-item', texto: x.mensaje }),
        x.citas && x.citas.length ? h('div', {}, x.citas.map(function (c) { return h('p', { clase: 'cita', texto: c }); })) : null,
        x.razon ? h('p', { clase: 'tenue', texto: x.razon }) : null,
        x.rechazo ? h('p', { clase: 'tenue', texto: x.rechazo }) : null,
        !x.citas && x.evidencia.length ? h('div', { clase: 'pistas' }, x.evidencia.map(function (e) { return h('span', { clase: 'pista', texto: e }); })) : null,
        x.citas && !x.citas.length && x.evidencia.length && x.fuente !== 'modelo' ? h('div', { clase: 'pistas' }, x.evidencia.map(function (e) { return h('span', { clase: 'pista', texto: e }); })) : null,
        x.fuente ? h('span', { clase: 'fuente', texto: FUENTES[x.fuente] }) : null,
        x.fichas.length ? enlacesFicha(x.fichas) : null,
        x.origen === 'casa' ? h('p', { clase: 'tenue', texto: 'Regla de la casa, sin estudio detrás.' }) : null
      ]);
    })));
    caja.appendChild(h('p', { clase: 'nota', texto: r.nota }));
  }

  /* Revisar y reescribir */
  function seccionRevisar() {
    const reglas = D.reglas, salida = h('div', { clase: 'resultado', hidden: true }), aviso = h('p', { clase: 'aviso', role: 'status' });
    const estado = h('p', { clase: 'linea-estado', role: 'status' });
    const marca = h('input', { type: 'text', id: 'r-marca', autocomplete: 'off', placeholder: 'Nombre del negocio', value: M.marca || '' });
    const texto = h('textarea', { id: 'r-texto', placeholder: 'Pega aquí el guion, el texto de la publicación o el mensaje.' });
    texto.value = M.texto || '';
    const titulos = h('textarea', { id: 'r-titulos', placeholder: 'Un título por línea, hasta 30 caracteres cada uno.' });
    titulos.value = M.titulos || '';
    const descripciones = h('textarea', { id: 'r-descripciones', placeholder: 'Una descripción por línea, hasta 90 caracteres.' });
    descripciones.value = M.descripciones || '';
    const cajaTexto = campo('Texto de la pieza', texto), cajaBusqueda = h('div', {}, [campo('Títulos', titulos), campo('Descripciones', descripciones)]);
    function alternar(c) { cajaTexto.hidden = c === 'busqueda'; cajaBusqueda.hidden = c !== 'busqueda'; }
    const canal = grupo(reglas.canales, [M.canal && reglas.canales[M.canal] ? M.canal : 'video-corto'], false, alternar);
    alternar(canal.valor());
    alCambiarCliente.push(function () { const c = clienteActivo(); if (c && c.perfil && c.perfil.marca && !marca.value.trim()) marca.value = c.perfil.marca; });
    function pieza() {
      const p = { canal: canal.valor() };
      if (marca.value.trim()) p.marca = marca.value.trim();
      if (p.canal === 'busqueda') { p.titulos = titulos.value; p.descripciones = descripciones.value; } else p.texto = texto.value;
      recordar({ canal: p.canal, marca: marca.value, texto: texto.value, titulos: titulos.value, descripciones: descripciones.value });
      return p;
    }
    function perfil() { const c = clienteActivo(); return c && c.perfil ? c.perfil : null; }
    let ultima = null, ultimaPieza = null;
    const reescritura = h('div', { clase: 'bloque', hidden: true });
    const botonClaude = h('button', { clase: 'accion', type: 'button', texto: 'Revisar con Claude' });
    const botonRapido = h('button', { clase: 'accion segunda', type: 'button', texto: 'Revisión rápida' });
    const botonManual = h('button', { clase: 'mini', type: 'button', texto: 'Con Claude o ChatGPT a mano' });
    function mostrar(r, p) {
      ultima = r; ultimaPieza = p;
      pintarRevision(salida, r);
      const acciones = h('div', {});
      if (hayClaude && !claudeBloqueado) acciones.appendChild(h('button', { clase: 'accion', type: 'button', texto: 'Reescribir con Claude', onclick: function () { reescribir(false); } }));
      acciones.appendChild(h('button', { clase: hayClaude && !claudeBloqueado ? 'mini' : 'accion segunda', type: 'button', texto: 'Reescribir a mano', onclick: function () { reescribir(true); } }));
      salida.appendChild(acciones);
      salida.hidden = false;
      reescritura.hidden = true;
      salida.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    function rapido() {
      aviso.textContent = ''; estado.textContent = '';
      let p, r;
      try { p = pieza(); r = C.revisar(p); } catch (e) { salida.hidden = true; aviso.textContent = e.message; return; }
      mostrar(r, p);
      rastro('revision', { canal: p.canal, puntaje: r.resumen.cumple + ' de ' + r.resumen.aplicables, fuente: 'palabras' });
    }
    async function conClaude() {
      aviso.textContent = '';
      let p, rub;
      try { p = pieza(); rub = C.rubrica(p); } catch (e) { aviso.textContent = e.message; return; }
      botonClaude.disabled = true; estado.textContent = 'Claude está leyendo la pieza…';
      try {
        const veredicto = await preguntar(rub.prompt);
        const r = C.verificar(p, veredicto);
        estado.textContent = '';
        mostrar(r, p);
        rastro('revision', { canal: p.canal, puntaje: r.resumen.cumple + ' de ' + r.resumen.aplicables, fuente: 'claude', aceptadas: r.verificacion.aceptadas, rechazadas: r.verificacion.rechazadas });
      } catch (e) { estado.textContent = ''; aviso.textContent = e && e.message && !e.code ? e.message : mensajeClaude(e); }
      botonClaude.disabled = false;
    }
    function manual() {
      aviso.textContent = '';
      let p, rub;
      try { p = pieza(); rub = C.rubrica(p); } catch (e) { aviso.textContent = e.message; return; }
      abrirManual('Revisar con un modelo', rub.prompt, function (v) {
        try { const r = C.verificar(p, v); mostrar(r, p); rastro('revision', { canal: p.canal, puntaje: r.resumen.cumple + ' de ' + r.resumen.aplicables, fuente: 'modelo a mano' }); }
        catch (e) { aviso.textContent = e.message; }
      });
    }
    botonClaude.addEventListener('click', conClaude);
    botonRapido.addEventListener('click', rapido);
    botonManual.addEventListener('click', manual);
    function disponibilidad() {
      const si = hayClaude && !claudeBloqueado;
      botonClaude.hidden = !si;
      botonRapido.className = si ? 'accion segunda' : 'accion';
      botonRapido.textContent = si ? 'Revisión rápida' : 'Revisar';
    }
    disponibles.push(disponibilidad);
    disponibilidad();

    function pintarBorrador(final, rondas, p) {
      vaciar(reescritura);
      reescritura.appendChild(h('h3', { texto: 'Versión nueva' }));
      rondas.forEach(function (r, i) {
        reescritura.appendChild(h('p', { clase: 'ronda', texto: 'Ronda ' + (i + 1) + ': ' + (r.aprobado ? 'pasa las reglas duras' : r.fallas.map(function (f) { return f.mensaje; }).join(' ')) }));
      });
      const v = final.validacion, b = final.borrador;
      const cuerpo = p.canal === 'busqueda'
        ? 'TÍTULOS\n' + (b.titulos || []).join('\n') + '\n\nDESCRIPCIONES\n' + (b.descripciones || []).join('\n')
        : (b.texto || '');
      reescritura.appendChild(h('div', { clase: 'borrador', texto: cuerpo }));
      reescritura.appendChild(h('p', { clase: 'linea-estado', texto: v.aprobado
        ? 'Pasa todas las reglas duras. Cumple ' + v.despues.cumple + ' de ' + v.despues.aplicables + ' puntos (antes ' + v.antes.cumple + ').'
        : 'No pasó: ' + v.fallas.map(function (f) { return f.mensaje; }).join(' ') }));
      if (v.pendientes_dato.length) {
        reescritura.appendChild(h('div', { clase: 'rotulo', texto: 'Llena estos datos antes de publicar' }));
        reescritura.appendChild(h('ul', {}, v.pendientes_dato.map(function (d) { return h('li', { texto: d }); })));
      }
      if (Array.isArray(b.cambios) && b.cambios.length) {
        reescritura.appendChild(h('div', { clase: 'rotulo', texto: 'Qué cambió' }));
        reescritura.appendChild(h('ul', {}, b.cambios.filter(function (x) { return typeof x === 'string'; }).slice(0, 6).map(function (x) { return h('li', { texto: x }); })));
      }
      const aviso2 = h('p', { clase: 'tenue' });
      reescritura.appendChild(h('div', {}, [
        h('button', { clase: 'mini', type: 'button', texto: 'Copiar', onclick: function () { copiar(cuerpo, aviso2); } }),
        h('button', { clase: 'mini', type: 'button', texto: 'Usar esta versión', onclick: function () {
          if (p.canal === 'busqueda') { titulos.value = (b.titulos || []).join('\n'); descripciones.value = (b.descripciones || []).join('\n'); } else texto.value = b.texto || '';
          recordar({ texto: texto.value, titulos: titulos.value, descripciones: descripciones.value });
          window.scrollTo(0, $('s-revisar').offsetTop);
        } })]));
      reescritura.appendChild(aviso2);
      reescritura.hidden = false;
      reescritura.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    async function reescribir(aMano) {
      if (!ultimaPieza) return;
      const p = ultimaPieza, pf = perfil();
      let fallasPrevias = [];
      if (ultima && ultima.modo === 'juez') fallasPrevias = ultima.revisiones.filter(function (x) { return x.fuente === 'modelo' && ['falta', 'parcial', 'alerta'].indexOf(x.estado) >= 0; }).map(function (x) { return x.titulo + ': ' + x.mensaje; }).slice(0, 6);
      if (aMano) {
        let enc;
        try { enc = C.encargo(p, pf, fallasPrevias); } catch (e) { aviso.textContent = e.message; return; }
        abrirManual('Reescribir con un modelo', enc.prompt, function (b) {
          const v = C.validarBorrador(p, b, pf);
          pintarBorrador({ borrador: b, validacion: v }, [v], p);
          rastro('reescritura', { canal: p.canal, aprobado: v.aprobado, rondas: 1, fuente: 'modelo a mano', fichas: enc.fichas });
        });
        return;
      }
      const rondas = [];
      let mejor = null, fallas = fallasPrevias, fichas = [];
      estado.textContent = '';
      for (let i = 0; i < 3; i++) {
        estado.textContent = 'Ronda ' + (i + 1) + ' de 3: Claude está escribiendo…';
        let enc, b;
        try { enc = C.encargo(p, pf, fallas); fichas = enc.fichas; b = await preguntar(enc.prompt); }
        catch (e) { estado.textContent = ''; aviso.textContent = e && e.message && !e.code ? e.message : mensajeClaude(e); break; }
        const v = C.validarBorrador(p, b, pf);
        rondas.push(v);
        const puntos = v.despues ? v.despues.cumple : -1;
        if (!mejor || (v.aprobado && !mejor.validacion.aprobado) || (v.aprobado === mejor.validacion.aprobado && puntos > (mejor.validacion.despues ? mejor.validacion.despues.cumple : -1))) mejor = { borrador: b, validacion: v };
        if (v.aprobado) break;
        fallas = v.fallas.map(function (f) { return f.mensaje; });
      }
      estado.textContent = '';
      if (mejor) {
        pintarBorrador(mejor, rondas, p);
        rastro('reescritura', { canal: p.canal, aprobado: mejor.validacion.aprobado, rondas: rondas.length, fuente: 'claude', fichas: fichas });
      }
    }
    return [h('h2', { texto: 'Revisar y reescribir' }),
      h('p', { clase: 'nota', texto: 'Claude califica cada punto copiando la frase que lo prueba; el panel comprueba que esa frase exista. Si no existe, el juicio no cuenta.' }),
      h('div', { clase: 'rotulo', texto: 'Tipo de pieza' }), canal, campo('Marca', marca), cajaTexto, cajaBusqueda,
      h('div', {}, [botonClaude, botonRapido]), botonManual, estado, aviso, salida, reescritura];
  }

  function campo(rotulo, entrada) { return h('div', {}, [h('label', { texto: rotulo, for: entrada.id || null }), entrada]); }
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
  function selector(opciones, valor, vacio, etiqueta) {
    const s = h('select', { 'aria-label': etiqueta });
    if (vacio) s.appendChild(h('option', { value: '', texto: vacio }));
    Object.keys(opciones).forEach(function (k) { s.appendChild(h('option', { value: k, texto: opciones[k] })); });
    s.value = valor || '';
    return s;
  }

  /* Clientes: perfil, pruebas, aprendizaje y rastro */
  function seccionClientes() {
    const raiz = h('div'), aviso = h('p', { clase: 'aviso', role: 'status' }), modo = h('p', { clase: 'tenue' });
    let pruebas = [], historial = [], mostrarNuevo = false;
    const CANAL_JUEZ = { instagram: 'video-corto', tiktok: 'video-corto', youtube: 'video-corto', facebook: 'publicacion', 'google-busqueda': 'busqueda', sitio: 'landing', whatsapp: 'mensaje', 'google-maps': 'publicacion' };
    function pintarModo() {
      const m = Almacen.modo();
      modo.textContent = m === 'cargando' ? 'Conectando con tu almacenamiento…' : m === 'cuenta' ? 'Se guarda en tu cuenta, en un espacio privado que solo tú ves.' : 'Se guarda solo en este dispositivo.';
    }
    async function cargar() {
      try { pruebas = await Almacen.listar('prueba'); historial = await Almacen.listar('historial'); } catch (e) { pruebas = []; historial = []; }
      pintar();
    }
    function formularioPerfil(c) {
      const p = c ? c.perfil || {} : {};
      const nombre = h('input', { type: 'text', id: 'c-nombre', maxlength: '80', value: c ? c.nombre : '', placeholder: 'Cómo lo llamas tú' });
      const marca = h('input', { type: 'text', id: 'c-marca', maxlength: '80', value: p.marca || '' });
      const giro = h('input', { type: 'text', id: 'c-giro', maxlength: '80', value: p.giro || '', placeholder: 'Por ejemplo, despacho penal' });
      const voz = h('textarea', { clase: 'corto', id: 'c-voz', placeholder: 'Cómo habla la marca: cercana, seria, de tú o de usted…' }); voz.value = p.voz || '';
      const publico = h('textarea', { clase: 'corto', id: 'c-publico', placeholder: 'A quién le habla' }); publico.value = p.publico || '';
      const ofertas = h('textarea', { clase: 'corto', id: 'c-ofertas', placeholder: 'Una oferta real por línea' }); ofertas.value = (p.ofertas || []).join('\n');
      const datos = h('textarea', { clase: 'corto', id: 'c-datos', placeholder: 'Un dato comprobable por línea: años, casos, zona, horarios' }); datos.value = (p.datos || []).join('\n');
      const prohibidas = h('textarea', { clase: 'corto', id: 'c-prohibidas', placeholder: 'Una palabra o frase prohibida por línea' }); prohibidas.value = (p.prohibidas || []).join('\n');
      const av = h('p', { clase: 'aviso', role: 'status' });
      const boton = h('button', { clase: 'accion', type: 'button', texto: c ? 'Guardar perfil' : 'Crear cliente', onclick: async function () {
        av.textContent = '';
        if (!nombre.value.trim()) { av.textContent = 'Ponle un nombre.'; return; }
        let perfil;
        try {
          const crudo = { marca: marca.value, giro: giro.value, voz: voz.value, publico: publico.value, ofertas: lineas(ofertas.value), datos: lineas(datos.value), prohibidas: lineas(prohibidas.value) };
          perfil = C.validarPerfil(crudo);
        } catch (e) { av.textContent = e.message; return; }
        const id = c ? c._id : nuevoId('cli');
        const doc = { tipo: 'cliente', nombre: Array.from(nombre.value.trim()).slice(0, 80).join(''), perfil: perfil, creado: c ? c.creado : new Date().toISOString() };
        boton.disabled = true;
        try { await Almacen.guardar(id, doc); activoId = id; recordar({ cliente: id }); mostrarNuevo = false; await cargarClientes(); }
        catch (e) { av.textContent = errorGuardado(e); }
        boton.disabled = false;
      } });
      return h('div', {}, [campo('Nombre', nombre), campo('Marca', marca), campo('Giro', giro), campo('Voz de marca', voz), campo('Público', publico),
        campo('Ofertas reales', ofertas), campo('Datos comprobables', datos), campo('Palabras prohibidas', prohibidas),
        h('p', { clase: 'tenue', texto: 'El escritor solo usa cifras que estén aquí o en la pieza; cualquier otra la marca como inventada.' }), boton, av]);
    }
    function formularioPrueba(c) {
      const canales = {};
      Object.keys(D.plan.canales).forEach(function (k) { canales[k] = D.plan.canales[k].nombre; });
      const canal = selector(canales, 'instagram', null, 'Canal');
      const metrica = h('p', { clase: 'tenue' });
      function pintarMetrica() { const x = D.plan.canales[canal.value]; metrica.textContent = 'Se mide: ' + x.evento + ' entre ' + x.base + '.'; }
      canal.addEventListener('change', pintarMetrica); pintarMetrica();
      const filas = h('div'), av = h('p', { clase: 'aviso', role: 'status' });
      const dims = D.juez.atributos;
      function agregar() {
        if (filas.children.length >= 6) return;
        const letra = String.fromCharCode(65 + filas.children.length);
        const nombre = h('input', { type: 'text', value: letra, maxlength: '40', 'aria-label': 'Nombre de la variante' });
        const txt = h('textarea', { clase: 'corto', placeholder: 'Texto de esta versión (opcional)', 'aria-label': 'Texto de la variante' });
        const sels = {};
        Object.keys(dims).forEach(function (d) { sels[d] = selector(dims[d].valores, '', 'Sin marcar', dims[d].nombre); });
        const est = h('p', { clase: 'tenue' });
        const detectar = h('button', { clase: 'mini', type: 'button', texto: 'Detectar con Claude', hidden: !(hayClaude && !claudeBloqueado), onclick: async function () {
          est.textContent = '';
          const p = { canal: CANAL_JUEZ[canal.value] || 'publicacion', texto: txt.value };
          if (p.canal === 'busqueda') { est.textContent = 'En anuncios de búsqueda los atributos se marcan a mano.'; return; }
          let rub;
          try { rub = C.rubrica(p); } catch (e) { est.textContent = 'Escribe el texto de esta versión.'; return; }
          detectar.disabled = true; est.textContent = 'Claude está leyendo…';
          try {
            const r = C.verificar(p, await preguntar(rub.prompt));
            Object.keys(r.atributos).forEach(function (d) { sels[d].value = r.atributos[d]; });
            est.textContent = Object.keys(r.atributos).length ? 'Listo. Revisa que estén bien.' : 'Claude no devolvió atributos válidos.';
          } catch (e) { est.textContent = mensajeClaude(e); }
          detectar.disabled = false;
        } });
        const fila = h('div', { clase: 'fila-var' }, [campo('Variante', nombre), txt, h('div', { clase: 'tres' }, Object.keys(dims).map(function (d) { return h('div', {}, [h('label', { texto: dims[d].nombre }), sels[d]]); })), detectar, est]);
        fila.leer = function () {
          const at = {};
          Object.keys(sels).forEach(function (d) { if (sels[d].value) at[d] = sels[d].value; });
          const v = { nombre: nombre.value.trim(), atributos: at, exitos: 0, total: 0 };
          if (txt.value.trim()) v.texto = Array.from(txt.value.trim()).slice(0, 2000).join('');
          return v;
        };
        filas.appendChild(fila);
      }
      agregar(); agregar();
      const guardar = h('button', { clase: 'accion', type: 'button', texto: 'Guardar prueba', onclick: async function () {
        av.textContent = '';
        const x = D.plan.canales[canal.value];
        const doc = { tipo: 'prueba', cliente: c._id, canal: canal.value, metrica: x.evento + ' entre ' + x.base, dataset: 'real', estado: 'abierta',
          variantes: Array.prototype.map.call(filas.children, function (f) { return f.leer(); }), creado: new Date().toISOString() };
        const id = nuevoId('pru');
        try { C.aprender({ pruebas: [{ id: id, variantes: doc.variantes }] }); } catch (e) { av.textContent = e.message; return; }
        guardar.disabled = true;
        try { await Almacen.guardar(id, doc); mostrarNuevo = false; await cargar(); } catch (e) { av.textContent = errorGuardado(e); }
        guardar.disabled = false;
      } });
      return h('div', { clase: 'bloque' }, [h('h3', { texto: 'Prueba nueva' }),
        h('p', { clase: 'nota', texto: 'Dos o más versiones de una misma pieza. Marca qué cambia entre ellas: así el cerebro aprende qué arranque, ángulo o formato le funciona a este cliente.' }),
        h('label', { texto: 'Canal' }), canal, metrica, filas,
        h('button', { clase: 'mini', type: 'button', texto: 'Agregar variante', onclick: agregar }), h('div', {}, [guardar]), av]);
    }
    function pintarPrueba(p) {
      const caja = h('div', { clase: 'fila-var' }), av = h('p', { clase: 'aviso', role: 'status' }), res = h('div');
      const nombreCanal = D.plan.canales[p.canal] ? D.plan.canales[p.canal].nombre : p.canal;
      caja.appendChild(h('p', { clase: 'titulo-item', texto: nombreCanal + ' · ' + p.metrica }));
      const entradas = p.variantes.map(function (v) {
        const e = h('input', { type: 'number', inputmode: 'numeric', min: String(v.exitos), step: '1', value: String(v.exitos), 'aria-label': 'Conducta de ' + v.nombre });
        const t = h('input', { type: 'number', inputmode: 'numeric', min: String(v.total), step: '1', value: String(v.total), 'aria-label': 'Alcance de ' + v.nombre });
        const at = Object.keys(v.atributos || {}).map(function (d) { return D.juez.atributos[d].valores[v.atributos[d]]; }).join(' · ');
        caja.appendChild(h('div', { clase: 'fila' }, [h('div', { clase: 'nombre' }, [h('label', { texto: 'Variante' }), h('p', { clase: 'texto-item', texto: v.nombre + (at ? ' · ' + at : '') })]),
          h('div', {}, [h('label', { texto: 'Conducta' }), e]), h('div', {}, [h('label', { texto: 'Alcance' }), t])]));
        return [e, t];
      });
      function pronosticar(variantes) {
        vaciar(res);
        if (variantes.some(function (v) { return !v.total; })) return;
        const r = C.comparar({ variantes: variantes.map(function (v) { return { nombre: v.nombre, exitos: v.exitos, total: v.total }; }) });
        res.appendChild(h('p', { clase: 'linea-estado', texto: r.mensaje }));
      }
      pronosticar(p.variantes);
      const actualizar = h('button', { clase: 'mini', type: 'button', texto: 'Actualizar conteos', onclick: async function () {
        av.textContent = '';
        const nuevas = copiaProfunda(p.variantes);
        for (let i = 0; i < nuevas.length; i++) {
          const e = Number(entradas[i][0].value), t = Number(entradas[i][1].value);
          if (!Number.isInteger(e) || !Number.isInteger(t) || e < 0 || e > t) { av.textContent = 'La conducta no puede ser mayor que el alcance.'; return; }
          if (e < nuevas[i].exitos || t < nuevas[i].total) { av.textContent = 'Los conteos acumulados no pueden bajar. Si te equivocaste, abre una prueba nueva.'; return; }
          nuevas[i].exitos = e; nuevas[i].total = t;
        }
        actualizar.disabled = true;
        try { await Almacen.guardar(p._id, Object.assign({}, p, { variantes: nuevas })); p.variantes = nuevas; pronosticar(nuevas); }
        catch (e) { av.textContent = errorGuardado(e); }
        actualizar.disabled = false;
      } });
      const cerrar = h('button', { clase: 'mini', type: 'button', texto: 'Cerrar prueba', onclick: async function () {
        if (cerrar.dataset.confirmar !== '1') { cerrar.dataset.confirmar = '1'; cerrar.textContent = 'Confirmar cierre'; return; }
        try {
          await Almacen.guardar(p._id, Object.assign({}, p, { estado: 'cerrada', cerrada: new Date().toISOString() }));
          const r = C.comparar({ variantes: p.variantes.map(function (v) { return { nombre: v.nombre, exitos: v.exitos, total: v.total }; }) });
          await rastro('cierre', { canal: p.canal, resumen: r.mensaje, fichas: ['medir-conducta-temprana'] });
          await cargar();
        } catch (e) { av.textContent = errorGuardado(e); }
      } });
      caja.appendChild(res);
      caja.appendChild(h('div', {}, [actualizar, cerrar]));
      caja.appendChild(av);
      return caja;
    }
    function pintarAprendizaje(c) {
      const cerradas = pruebas.filter(function (p) { return p.estado === 'cerrada'; }).map(function (p) {
        return { id: p._id, cliente: p.cliente, dataset: p.dataset || 'real', variantes: p.variantes.map(function (v) { return { nombre: v.nombre, atributos: v.atributos || {}, exitos: v.exitos, total: v.total }; }) };
      });
      const caja = h('div', { clase: 'bloque' }, [h('h3', { texto: 'Lo que ha aprendido' })]);
      let r;
      try { r = C.aprender({ pruebas: cerradas, cliente: c._id }); } catch (e) { caja.appendChild(h('p', { clase: 'aviso', texto: e.message })); return caja; }
      const propias = cerradas.filter(function (p) { return p.cliente === c._id; }).length;
      caja.appendChild(h('p', { clase: 'tenue', texto: propias + (propias === 1 ? ' prueba cerrada' : ' pruebas cerradas') + ' de este cliente y ' + (cerradas.length - propias) + ' de tus otros clientes.' }));
      if (r.recomendaciones.length) r.recomendaciones.slice(0, 6).forEach(function (x) { caja.appendChild(h('p', { clase: 'mensaje', texto: x.mensaje })); });
      else caja.appendChild(h('p', { clase: 'texto-item', texto: r.sin_datos + ' Cierra al menos dos pruebas que cambien el mismo atributo.' }));
      Object.keys(r.dimensiones).forEach(function (d) {
        const dim = r.dimensiones[d];
        if (!dim.valores.length) return;
        caja.appendChild(h('div', { clase: 'rotulo', texto: dim.nombre }));
        dim.valores.forEach(function (v) {
          const n = v.cliente || v.global;
          caja.appendChild(h('div', { clase: 'dato-fila' }, [h('b', { texto: v.nombre }), h('span', { texto: (n.lift > 0 ? '+' : '') + n.lift + ' % · ' + probTexto(n.prob_arriba) + ' de ir arriba' })]));
        });
      });
      caja.appendChild(h('p', { clase: 'nota', texto: r.nota }));
      caja.appendChild(enlacesFicha(['medir-conducta-temprana', 'viral-impredecible']));
      return caja;
    }
    function pintarRastro(c) {
      const propios = historial.filter(function (x) { return x.cliente === c._id; }).sort(function (a, b) { return a.fecha < b.fecha ? 1 : -1; }).slice(0, 10);
      const caja = h('div', { clase: 'bloque' }, [h('h3', { texto: 'Rastro' })]);
      if (!propios.length) { caja.appendChild(h('p', { clase: 'tenue', texto: 'Aquí queda cada revisión, reescritura y prueba cerrada de este cliente.' })); return caja; }
      const nombres = { revision: 'Revisión', reescritura: 'Reescritura', cierre: 'Prueba cerrada' };
      propios.forEach(function (x) {
        const detalle = x.accion === 'cierre' ? x.resumen : x.accion === 'reescritura' ? (x.aprobado ? 'pasó las reglas duras' : 'no pasó') + ' · ' + x.rondas + ' ronda' + (x.rondas === 1 ? '' : 's') : x.puntaje + ' · ' + x.fuente;
        caja.appendChild(h('div', { clase: 'dato-fila' }, [h('b', { texto: (nombres[x.accion] || x.accion) + ' · ' + new Date(x.fecha).toLocaleDateString('es-MX') }), h('span', { texto: detalle || '' })]));
      });
      return caja;
    }
    function exportar(c) {
      const doc = { formato: 'verdugo-cerebro-cliente', version: 1, nombre: c.nombre, perfil: c.perfil || {},
        pruebas: pruebas.filter(function (p) { return p.cliente === c._id; }).map(function (p) {
          return { id: p._id, canal: p.canal, metrica: p.metrica, dataset: p.dataset || 'real', estado: p.estado, variantes: p.variantes };
        }) };
      abrirCopia('Datos de ' + c.nombre, JSON.stringify(doc, null, 1), 'Mismo formato que lee Verdugo con «cerebro importar». Contiene datos del cliente: no lo subas a GitHub.');
    }
    function importar() {
      const area = h('textarea', { clase: 'copia', placeholder: 'Pega aquí el JSON exportado' }), av = h('p', { clase: 'aviso', role: 'status' });
      abrirHoja([h('h3', { texto: 'Importar cliente' }), area, h('button', { clase: 'accion', type: 'button', texto: 'Importar', onclick: async function () {
        const d = extraerJSON(area.value);
        if (!d || d.formato !== 'verdugo-cerebro-cliente' || d.version !== 1) { av.textContent = 'No es un archivo de cliente de Verdugo.'; return; }
        try {
          const perfil = C.validarPerfil(d.perfil || {});
          const ps = Array.isArray(d.pruebas) ? d.pruebas : [];
          C.aprender({ pruebas: ps.map(function (p) { return { id: String(p.id), variantes: p.variantes }; }) });
          const id = nuevoId('cli');
          await Almacen.guardar(id, { tipo: 'cliente', nombre: Array.from(String(d.nombre || 'Importado')).slice(0, 80).join(''), perfil: perfil, creado: new Date().toISOString() });
          for (let i = 0; i < ps.length; i++) {
            const p = ps[i];
            await Almacen.guardar(nuevoId('pru'), { tipo: 'prueba', cliente: id, canal: String(p.canal || ''), metrica: String(p.metrica || ''), dataset: p.dataset === 'demo' ? 'demo' : 'real', estado: p.estado === 'cerrada' ? 'cerrada' : 'abierta', variantes: p.variantes, creado: new Date().toISOString() });
          }
          activoId = id; recordar({ cliente: id }); cerrarHoja(); await cargarClientes(); await cargar();
        } catch (e) { av.textContent = e && e.message ? e.message : errorGuardado(e); }
      } }), av]);
    }
    function pintar() {
      vaciar(raiz);
      const c = clienteActivo();
      raiz.appendChild(modo);
      if (Almacen.modo() === 'cargando') return;
      const lista = h('div', {}, clientes.map(function (x) {
        return h('div', { clase: 'dato-fila' }, [h('b', { texto: x.nombre }), h('button', { clase: 'enlace', type: 'button', style: 'margin:0', texto: x._id === activoId ? 'Activo' : 'Abrir', onclick: function () {
          activoId = x._id; recordar({ cliente: x._id }); pintarSelector(); alCambiarCliente.forEach(function (f) { f(); });
        } })]);
      }));
      raiz.appendChild(lista);
      raiz.appendChild(h('div', {}, [h('button', { clase: 'mini', type: 'button', texto: 'Cliente nuevo', onclick: function () { mostrarNuevo = true; activoId = ''; pintarSelector(); pintar(); } }),
        h('button', { clase: 'mini', type: 'button', texto: 'Importar', onclick: importar })]));
      if (!c) {
        if (mostrarNuevo || !clientes.length) raiz.appendChild(h('div', { clase: 'bloque' }, [h('h3', { texto: 'Cliente nuevo' }), formularioPerfil(null)]));
        return;
      }
      raiz.appendChild(h('div', { clase: 'bloque' }, [h('h3', { texto: c.nombre }), formularioPerfil(c)]));
      const abiertas = pruebas.filter(function (p) { return p.cliente === c._id && p.estado !== 'cerrada'; });
      const bloque = h('div', { clase: 'bloque' }, [h('h3', { texto: 'Pruebas abiertas' })]);
      if (!abiertas.length) bloque.appendChild(h('p', { clase: 'tenue', texto: 'Sin pruebas abiertas.' }));
      abiertas.forEach(function (p) { bloque.appendChild(pintarPrueba(p)); });
      bloque.appendChild(h('button', { clase: 'mini', type: 'button', texto: 'Prueba nueva', onclick: function () { mostrarNuevo = true; pintar(); } }));
      raiz.appendChild(bloque);
      if (mostrarNuevo) raiz.appendChild(formularioPrueba(c));
      raiz.appendChild(pintarAprendizaje(c));
      raiz.appendChild(pintarRastro(c));
      const borrar = h('button', { clase: 'mini peligro', type: 'button', texto: 'Borrar cliente', onclick: async function () {
        if (borrar.dataset.confirmar !== '1') { borrar.dataset.confirmar = '1'; borrar.textContent = 'Confirmar: borra perfil, pruebas y rastro'; return; }
        try {
          const ids = pruebas.filter(function (p) { return p.cliente === c._id; }).map(function (p) { return p._id; })
            .concat(historial.filter(function (x) { return x.cliente === c._id; }).map(function (x) { return x._id; }));
          for (let i = 0; i < ids.length; i++) await Almacen.borrar(ids[i]);
          await Almacen.borrar(c._id);
          activoId = ''; recordar({ cliente: '' }); await cargarClientes(); await cargar();
        } catch (e) { aviso.textContent = errorGuardado(e); }
      } });
      raiz.appendChild(h('div', { clase: 'bloque' }, [h('button', { clase: 'mini', type: 'button', texto: 'Exportar datos', onclick: function () { exportar(c); } }), borrar, aviso]));
    }
    alCambiarCliente.push(function () { mostrarNuevo = false; pintar(); });
    Almacen.alCambiar(function () { pintarModo(); cargar(); });
    disponibles.push(function () { pintar(); });
    pintarModo();
    pintar();
    return [h('h2', { texto: 'Clientes' }),
      h('p', { clase: 'nota', texto: 'Perfil de marca, pruebas y lo que el cerebro aprende de cada uno. El perfil le dice al escritor qué datos puede usar y qué palabras no.' }), raiz];
  }

  /* Pronóstico */
  function seccionPronostico() {
    const filas = h('div'), salida = h('div', { clase: 'resultado', hidden: true }), aviso = h('p', { clase: 'aviso', role: 'status' });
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
      vaciar(salida);
      salida.appendChild(h('p', { clase: 'mensaje', texto: r.mensaje }));
      salida.appendChild(h('ul', { clase: 'lista' }, r.variantes.map(function (v) {
        return h('li', {}, [
          h('p', { clase: 'titulo-item', texto: v.nombre + ' · ' + pct(v.probabilidad_mejor) + ' de probabilidad de ser la mejor' }),
          h('p', { clase: 'texto-item', texto: v.exitos + ' de ' + v.total + (v.tasa === null ? '' : ' · tasa ' + pct(v.tasa)) + ' · rango creíble de ' + pct(v.intervalo[0]) + ' a ' + pct(v.intervalo[1]) }),
          h('div', { clase: 'barra' }, [h('i', { style: 'width:' + Math.round(v.probabilidad_mejor * 100) + '%' })])
        ]);
      })));
      salida.appendChild(h('p', { clase: 'nota', texto: r.nota + ' Para que el cerebro aprenda de esta prueba, regístrala en Clientes.' }));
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
      filas, h('button', { clase: 'accion', type: 'button', texto: 'Calcular', onclick: calcular }),
      h('button', { clase: 'accion segunda', type: 'button', texto: 'Agregar variante', onclick: function () { agregar(); } }), aviso, salida,
      h('div', { clase: 'resultado' }, [h('h3', { texto: 'Cuánto alcance necesito' }),
        h('p', { clase: 'nota', texto: 'Antes de probar, revisa si tu alcance da para ver la diferencia.' }),
        h('div', { clase: 'par' }, [campo('Tasa actual, en %', base), campo('Mejora que buscas, en %', mejora)]),
        h('button', { clase: 'accion segunda', type: 'button', texto: 'Calcular alcance', onclick: alcance }), avisoMuestra, salidaMuestra])];
  }

  /* Plan */
  function seccionPlan() {
    const plan = D.plan, salida = h('div', { clase: 'resultado', hidden: true }), aviso = h('p', { clase: 'aviso', role: 'status' });
    const nombres = function (objeto) { const o = {}; Object.keys(objeto).forEach(function (k) { o[k] = objeto[k].nombre; }); return o; };
    const objetivo = grupo(nombres(plan.objetivos), [M.objetivo && plan.objetivos[M.objetivo] ? M.objetivo : 'ambos'], false, function () {});
    const canales = grupo(nombres(plan.canales), Array.isArray(M.canales) ? M.canales : ['instagram', 'tiktok', 'whatsapp', 'google-maps'], true, function () {});
    const giro = h('input', { type: 'text', id: 'p-giro', placeholder: 'Por ejemplo, despacho de abogados', value: M.giro || '', maxlength: '80' });
    alCambiarCliente.push(function () { const c = clienteActivo(); if (c && c.perfil && c.perfil.giro) giro.value = c.perfil.giro; });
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
      pintar(r); salida.hidden = false; salida.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    function bloque(titulo, hijos) { return h('div', {}, [h('div', { clase: 'rotulo', texto: titulo })].concat(hijos)); }
    function pintar(r) {
      const pilar = {}; r.pilares.forEach(function (p) { pilar[p.id] = p.titulo; });
      vaciar(salida);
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
      const ls = ['PLAN · ' + (r.giro ? r.giro + ' · ' : '') + r.objetivo_nombre, 'Reparto: ' + r.reparto.marca + ' marca, ' + r.reparto.activacion + ' activación. ' + r.reparto.nota, '', 'ANTES DE PUBLICAR'];
      r.bases.forEach(function (b) { ls.push('- ' + b.accion); });
      r.calendario.forEach(function (s) {
        ls.push('', 'SEMANA ' + s.semana);
        s.piezas.forEach(function (p) { ls.push('- ' + pilar[p.pilar] + ' · ' + plan.canales[p.canal].nombre + ' · ' + plan.propositos[p.proposito]); });
        ls.push('Prueba: ' + s.experimento.descripcion);
      });
      ls.push('', 'QUÉ MEDIR');
      r.metricas.forEach(function (m) { ls.push('- ' + m.nombre + ': ' + m.principal); });
      ls.push('');
      r.advertencias.forEach(function (a) { ls.push(a.texto); });
      return ls.join('\n');
    }
    return [h('h2', { texto: 'Plan de contenido y medición' }),
      h('p', { clase: 'nota', texto: 'Arma un mes de trabajo con lo que dicen las fichas: qué dejar listo, qué publicar, qué probar y qué número mirar.' }),
      h('div', { clase: 'rotulo', texto: 'Objetivo' }), objetivo, h('div', { clase: 'rotulo', texto: 'Canales' }), canales, campo('Giro del negocio', giro),
      h('div', { clase: 'par' }, [campo('Piezas por semana', piezas), campo('Semanas', semanas)]), campo('Pauta mensual en pesos', pauta),
      h('button', { clase: 'accion', type: 'button', texto: 'Armar plan', onclick: armar }), aviso, salida];
  }

  /* Banco de evaluación */
  function seccionBanco() {
    const reglas = D.reglas, aviso = h('p', { clase: 'aviso', role: 'status' }), cuenta = h('p', { clase: 'linea-estado' }), salida = h('div');
    const estado = h('p', { clase: 'linea-estado', role: 'status' });
    let items = [];
    const canal = grupo(reglas.canales, ['video-corto'], false, function () { pintarEtiquetas(); });
    const texto = h('textarea', { id: 'b-texto', placeholder: 'Pega una pieza real.' });
    const titulos = h('textarea', { clase: 'corto', id: 'b-titulos', placeholder: 'Títulos, uno por línea' });
    const descripciones = h('textarea', { clase: 'corto', id: 'b-descripciones', placeholder: 'Descripciones, una por línea' });
    const cajaBusq = h('div', {}, [campo('Títulos', titulos), campo('Descripciones', descripciones)]);
    const etiquetas = h('div');
    let grupos = {};
    function pieza() {
      const p = { canal: canal.valor() };
      if (p.canal === 'busqueda') { p.titulos = titulos.value; p.descripciones = descripciones.value; } else p.texto = texto.value;
      return p;
    }
    function pintarEtiquetas() {
      vaciar(etiquetas); grupos = {};
      const c = canal.valor();
      texto.parentNode && (texto.parentNode.hidden = c === 'busqueda');
      cajaBusq.hidden = c !== 'busqueda';
      const ids = reglas.reglas.filter(function (r) { return r.canales.indexOf(c) >= 0 && (tiene(D.juez.preguntas, r.id) || r.id === 'sin-promesas'); });
      ids.forEach(function (r) {
        const opciones = r.id === 'sin-promesas' ? { cumple: 'No promete de más', alerta: 'Promete de más' } : { cumple: 'Cumple', parcial: 'A medias', falta: 'Falta' };
        grupos[r.id] = grupo(opciones, [], false, function () {});
        etiquetas.appendChild(h('div', {}, [h('div', { clase: 'rotulo', texto: r.titulo }), h('p', { clase: 'tenue', texto: D.juez.preguntas[r.id] || D.juez.promesas }), grupos[r.id]]));
      });
    }
    function tiene(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
    async function cargar() {
      try { items = await Almacen.listar('banco'); } catch (e) { items = []; }
      cuenta.textContent = items.length + (items.length === 1 ? ' pieza calificada' : ' piezas calificadas') + '. Con 150 o más el acuerdo empieza a ser confiable.';
    }
    const guardar = h('button', { clase: 'accion', type: 'button', texto: 'Guardar calificación', onclick: async function () {
      aviso.textContent = '';
      const p = pieza();
      try { C.revisar(p); } catch (e) { aviso.textContent = e.message; return; }
      const et = {};
      Object.keys(grupos).forEach(function (k) { const v = grupos[k].valor(); if (v) et[k] = v; });
      if (!Object.keys(et).length) { aviso.textContent = 'Califica al menos un punto.'; return; }
      const doc = Object.assign({ tipo: 'banco', etiquetador: 'humano', etiquetas: et, creado: new Date().toISOString() }, p);
      guardar.disabled = true;
      try { await Almacen.guardar(nuevoId('ban'), doc); texto.value = ''; titulos.value = ''; descripciones.value = ''; pintarEtiquetas(); await cargar(); aviso.textContent = 'Guardada.'; }
      catch (e) { aviso.textContent = errorGuardado(e); }
      guardar.disabled = false;
    } });
    function itemsMedibles() {
      return items.map(function (x) {
        const it = { id: x._id, etiquetador: x.etiquetador, etiquetas: x.etiquetas, canal: x.canal };
        ['texto', 'marca', 'titulos', 'descripciones'].forEach(function (k) { if (x[k] !== undefined) it[k] = x[k]; });
        return it;
      });
    }
    function pintarMedicion(r, fuente) {
      vaciar(salida);
      if (!r.global.n) { salida.appendChild(h('p', { clase: 'tenue', texto: 'Sin puntos comparables todavía.' })); return; }
      salida.appendChild(h('div', { clase: 'cifra' }, [Math.round(r.global.acuerdo * 100) + ' %', h('small', { texto: 'de acuerdo con tus calificaciones · ' + fuente })]));
      salida.appendChild(h('p', { clase: 'tenue', texto: r.global.n + ' puntos comparados · kappa ' + (r.global.kappa === null ? 'sin dato' : r.global.kappa) + ' (0 es azar, 1 es acuerdo total)' }));
      if (r.aviso) salida.appendChild(h('p', { clase: 'aviso', texto: r.aviso }));
      const nombre = {}; reglas.reglas.forEach(function (x) { nombre[x.id] = x.titulo; });
      Object.keys(r.reglas).forEach(function (k) {
        const m = r.reglas[k];
        salida.appendChild(h('div', { clase: 'dato-fila' }, [h('b', { texto: nombre[k] || k }), h('span', { texto: Math.round(m.acuerdo * 100) + ' % · ' + m.n + ' puntos' })]));
      });
    }
    const medirRapido = h('button', { clase: 'mini', type: 'button', texto: 'Medir revisión por palabras', onclick: function () {
      aviso.textContent = '';
      if (!items.length) { aviso.textContent = 'Primero califica piezas.'; return; }
      try { pintarMedicion(C.medir({ items: itemsMedibles() }), 'revisión por palabras'); } catch (e) { aviso.textContent = e.message; }
    } });
    const medirClaude = h('button', { clase: 'mini', type: 'button', texto: 'Medir a Claude', onclick: async function () {
      aviso.textContent = '';
      if (!items.length) { aviso.textContent = 'Primero califica piezas.'; return; }
      const lote = itemsMedibles().slice(-20), resultados = {};
      medirClaude.disabled = true;
      for (let i = 0; i < lote.length; i++) {
        estado.textContent = 'Claude califica la pieza ' + (i + 1) + ' de ' + lote.length + '…';
        const it = lote[i], p = { canal: it.canal };
        ['texto', 'marca', 'titulos', 'descripciones'].forEach(function (k) { if (it[k] !== undefined) p[k] = it[k]; });
        try { resultados[it.id] = C.verificar(p, await preguntar(C.rubrica(p).prompt)); }
        catch (e) { aviso.textContent = mensajeClaude(e); break; }
      }
      estado.textContent = '';
      medirClaude.disabled = false;
      const medidos = lote.filter(function (it) { return resultados[it.id]; });
      if (medidos.length) pintarMedicion(C.medir({ items: medidos, resultados: resultados }), 'Claude con citas verificadas, ' + medidos.length + ' piezas');
    } });
    disponibles.push(function () { medirClaude.hidden = !(hayClaude && !claudeBloqueado); });
    medirClaude.hidden = true;
    const exportar = h('button', { clase: 'mini', type: 'button', texto: 'Exportar banco', onclick: function () {
      abrirCopia('Banco de evaluación', JSON.stringify({ items: itemsMedibles() }, null, 1), 'Se mide en Verdugo con «cerebro banco».');
    } });
    const cajaTexto = campo('Pieza', texto);
    Almacen.alCambiar(cargar);
    pintarEtiquetas();
    return [h('h2', { texto: 'Banco de evaluación' }),
      h('p', { clase: 'nota', texto: 'Califica piezas reales tú mismo. Después el panel mide qué tan seguido el cerebro coincide contigo, regla por regla. Sin esto, decir que «entiende» es fe.' }),
      cuenta, h('div', { clase: 'rotulo', texto: 'Tipo de pieza' }), canal, cajaTexto, cajaBusq, etiquetas, guardar, aviso,
      h('div', { clase: 'bloque' }, [h('h3', { texto: 'Medir' }), medirRapido, medirClaude, exportar, estado, salida])];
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
      vaciar(lista);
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
  const PESTANAS = [['revisar', 'Revisar', seccionRevisar], ['clientes', 'Clientes', seccionClientes], ['pronostico', 'Pronóstico', seccionPronostico],
    ['plan', 'Plan', seccionPlan], ['banco', 'Banco', seccionBanco], ['biblioteca', 'Biblioteca', seccionBiblioteca]];
  const fuentes = {};
  D.conocimiento.fichas.forEach(function (f) { f.fuentes.forEach(function (s) { fuentes[s.url] = true; }); });
  $('bajada').textContent = 'Claude califica y escribe; el panel verifica cada cita y cada cifra. Fichas con fuente, pruebas por cliente y aprendizaje con tus propios datos. No promete resultados.';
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
  pintarSelector();
  Almacen.alCambiar(function () { cargarClientes(); });
  $('pie').appendChild(h('p', { texto: D.conocimiento.fichas.length + ' fichas · ' + Object.keys(fuentes).length + ' fuentes · revisado el ' + D.conocimiento.revisado + ' · versión ' + D.version }));
  ['No mide actividad cerebral: aplica hallazgos publicados y pronostica con conducta temprana.', 'No predice viralidad ni ventas.',
    'No publica ni envía nada. Lo que escribes se queda en tu cuenta o en este dispositivo.'].forEach(function (t) { $('pie').appendChild(h('p', { texto: t })); });
})();
