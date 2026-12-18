// =====================================================================
// DIAGRAMADOR UML 2.5 · diagramas/lienzo/editor_uml.js
// Lienzo SVG interactivo, Undo/Redo, WebSocket + Bloqueos y QA.
// El asistente IA vive en asistente_ia/static/asistente_ia/js/asistente_editor.js

document.addEventListener('alpine:init', () => {
  Alpine.data('editorUML', () => ({
    // Estado y métodos del asistente IA (chat, voz, imagen): asistente_ia/static/asistente_ia/js/asistente_editor.js
    ...globalThis.asistenteEditorUML(),
    diagramaId: '',
    diagramaSlug: '',
    rutasApi: {},
    puedeEditar: false,
    usuarioActual: { id: '', nombre: '' },
    modelo: { esquema_version: 2, clases: [], relaciones: [], notas: [], metadatos: {} },
    validacion: { valido: true, puntaje: 100, hallazgos: [] },
    qaValidando: false,
    qaError: '',
    bloqueos: {},
    conectados: [],
    cursoresRemotos: {},
    revision: 1,
    modeloBase: null,
    conflictosEdicion: [],
    guardandoEnCurso: false,
    eventosPendientesWs: [],
    estadoGuardado: 'Sincronizado',
    latenciaMs: null,
    wsConectado: false,
    ws: null,

    // Interacción del lienzo (estilo draw.io)
    herramienta: 'seleccionar',
    seleccionadoId: null,
    seleccionMultiple: [],
    marcoSeleccion: null,
    espacioPulsado: false,
    punteroActivo: null,
    tipoSeleccion: null,
    origenRelacionId: null,
    claseHoverId: null,
    estiloLinea: 'ortogonal',
    ajusteCuadricula: true,
    conexionBorrador: null,
    redimensionando: null,
    arrastrandoPaleta: false,
    filtroPaleta: '',
    paletaSecciones: {
      clasificadores: true,
      relaciones: true,
      patrones: true,
      explorador: true,
    },
    zoom: 1,
    panX: 24,
    panY: 24,
    arrastrando: null,
    panInicio: null,
    edicionInline: null,

    // Undo / Redo
    historialAtras: [],
    historialAdelante: [],

    // Panel derecho (Chat IA activo por defecto; propiedades en modales tipo Enterprise Architect)
    pestanaDerecha: 'ia',

    // Modal de especificación de método
    modalMetodoAbierto: false,
    claseMetodoEditando: null,
    metodoEditando: null,
    formMetodo: {
      descripcion_funcional: '',
      tipo_operacion: 'business_action',
      exposicion: 'user_action',
      metodo_http: 'POST',
      ruta: '',
      precondiciones_txt: '',
      postcondiciones_txt: '',
    },

    // Modal XMI
    modalXmiAbierto: false,
    xmiListo: false,
    tabXmi: 'xmi11',
    previewXmi: 'Cargando XMI…',
    previewXmiCache: {},

    cambiosSinGuardar: false,
    tourAbierto: false,
    tourPaso: 0,
    tourPasos: [
      {
        titulo: '1. Paleta UML 2.5 (izquierda)',
        texto: 'Agrega Clases, Interfaces, Abstractas, Enumeraciones, Notas y cualquiera de las 7 relaciones UML 2.5 con multiplicidades y clase asociativa.',
      },
      {
        titulo: '2. Lienzo interactivo y tiempo real',
        texto: 'Arrastra elementos libremente. Al seleccionar una clase se adquiere un bloqueo exclusivo en Redis para evitar colisiones entre colaboradores.',
      },
      {
        titulo: '3. Propiedades directas tipo Enterprise Architect',
        texto: 'Haz doble clic en cualquier clase, relación o nota (o usa la barra flotante Propiedades) para editar atributos, parámetros, multiplicidades y reglas de negocio.',
      },
      {
        titulo: '4. IA Equipo (texto, voz y foto)',
        texto: 'Habla por micrófono, sube una foto de pizarra o consulta «¿Qué hizo cada uno?». Todas las propuestas de la IA requieren confirmación antes de tocar el lienzo.',
      },
      {
        titulo: '5. Calidad QA, XMI y Generador Full-Stack',
        texto: 'Revisa el índice QA, exporta XMI 1.1 a Enterprise Architect y entra a «Generar Código» para editar estilos Flutter ThemeV2 y descargar Spring Boot + Flutter.',
      },
    ],
    _timerGuardado: null,
    _timerCursor: 0,

    iniciar() {
      const raiz = this.$el;
      // Los menús Alpine anidados cambian $el/$root. Conserva las rutas del editor.
      this.rutasApi = {...raiz.dataset};
      this.diagramaId = raiz.dataset.diagramaId;
      this.diagramaSlug = raiz.dataset.diagramaSlug;
      this.puedeEditar = raiz.dataset.puedeEditar === '1';

      this.modelo = JSON.parse(document.getElementById('datos-modelo-inicial').textContent);
      this.modeloBase = this._copiar(this.modelo);
      this.revision = Number(raiz.dataset.revision || 1);
      this.validacion = JSON.parse(document.getElementById('datos-validacion-inicial').textContent);
      this.bloqueos = JSON.parse(document.getElementById('datos-bloqueos-inicial').textContent);
      this.usuarioActual = JSON.parse(document.getElementById('datos-usuario-actual').textContent);
      window.addEventListener('beforeunload', (evento) => {
        if (this.cambiosSinGuardar || this.guardandoEnCurso || this.conflictosEdicion.length) {
          evento.preventDefault();
          evento.returnValue = '';
        }
      });

      window.addEventListener('keydown', e => this.teclaLienzo(e));
      window.addEventListener('keyup', e => {
        if (e.code === 'Space') this.espacioPulsado = false;
      });

      this.medirLatencia();
      setInterval(() => this.medirLatencia(), 25000);
      setInterval(() => this.limpiarCursoresInactivos(), 3000);
      setInterval(() => {
        if (this.wsConectado) this.enviarWs({ tipo: 'PING_PRESENCIA' });
      }, 25000);
      this.consultarSaludIa();
      if (new URLSearchParams(window.location.search).get('foto') === '1') {
        this.canalChat = 'privado';
        this.pestanaDerecha = 'ia';
        this.cargarHistorialIa('privado');
      }
      this.conectarWebSocket();
      this.conectarWebSocketIa();
      if (!localStorage.getItem('diagramador_tour_visto')) {
        this.tourAbierto = true;
        this.tourPaso = 0;
      }
    },

    iniciarTour() {
      this.tourPaso = 0;
      this.tourAbierto = true;
    },

    cerrarTour() {
      this.tourAbierto = false;
      localStorage.setItem('diagramador_tour_visto', '1');
    },

    csrf() {
      const m = document.cookie.match(/csrftoken=([^;]+)/);
      return m ? decodeURIComponent(m[1]) : '';
    },

    async medirLatencia() {
      const inicio = performance.now();
      try {
        const res = await fetch(this.rutasApi.urlPing);
        if (res.ok) this.latenciaMs = Math.round(performance.now() - inicio);
      } catch (_) {
        this.latenciaMs = null;
      }
    },

    // --- WebSocket de colaboración (presencia, bloqueos, cursores, sync) ---
    conectarWebSocket() {
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const url = `${proto}//${window.location.host}/ws/colaboracion/${this.diagramaId}/`;
      try {
        this.ws = new WebSocket(url);
      } catch (_) {
        return;
      }
      this.ws.onopen = () => {
        this.wsConectado = true;
        this.resincronizar();
      };
      this.ws.onclose = (evento) => {
        this.wsConectado = false;
        this.conectados = [];
        this.cursoresRemotos = {};
        if (![4401, 4403].includes(evento.code)) setTimeout(() => this.conectarWebSocket(), 2500);
      };
      this.ws.onmessage = (evento) => {
        try {
          const data = JSON.parse(evento.data);
          this.procesarEventoWs(data);
        } catch (_) {}
      };
    },

    enviarWs(payload) {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify(payload));
      }
    },

    procesarEventoWs(ev) {
      if (ev.tipo === 'PRESENCIA') {
        this.conectados = ev.conectados || [];
        if (ev.bloqueos) this.bloqueos = ev.bloqueos;
        // Limpiar cursores de colaboradores que salieron de la sala
        const activos = new Set(this.conectados.map(p => String(p.usuario_id)));
        const vigentes = {};
        for (const [uid, cur] of Object.entries(this.cursoresRemotos || {})) {
          if (activos.has(String(uid))) vigentes[uid] = cur;
        }
        this.cursoresRemotos = vigentes;
      } else if (ev.tipo === 'ELEMENTO_BLOQUEADO') {
        this.bloqueos = { ...this.bloqueos, [ev.elemento_id]: ev.bloqueado_por };
      } else if (ev.tipo === 'ELEMENTO_DESBLOQUEADO') {
        const copia = { ...this.bloqueos };
        delete copia[ev.elemento_id];
        this.bloqueos = copia;
      } else if (ev.tipo === 'BLOQUEO_RECHAZADO') {
        window.mostrarToast('warning', `${ev.bloqueado_por?.nombre || 'Otro colaborador'} está editando este elemento.`);
      } else if (ev.tipo === 'CURSOR' && String(ev.usuario_id) !== String(this.usuarioActual.id)) {
        const uid = String(ev.usuario_id);
        const color = this.colorColaborador(uid, ev.color);
        if (!(this.conectados || []).some((p) => String(p.usuario_id) === uid)) {
          this.conectados = [
            ...(this.conectados || []),
            { usuario_id: uid, nombre: ev.nombre || 'Colaborador', rol: ev.rol || 'editor', color },
          ];
        }
        this.cursoresRemotos = {
          ...this.cursoresRemotos,
          [uid]: {
            usuario_id: uid,
            nombre: ev.nombre || 'Colaborador',
            color,
            rol: ev.rol || '',
            x: ev.x,
            y: ev.y,
            vistoEn: Date.now(),
          },
        };
      } else if (ev.tipo === 'DIAGRAMA_ACTUALIZADO') {
        if (ev.modelo) {
          // Mientras el PATCH está en vuelo se desconoce cuál revisión le corresponde.
          // El ACK HTTP decide la revisión antes de fusionar cualquier difusión posterior.
          if (this.guardandoEnCurso) {
            if (ev.revision > this.revision && !this.eventosPendientesWs.some(x => x.revision === ev.revision)) {
              this.eventosPendientesWs.push(ev);
            }
            return;
          }
          if (ev.revision <= this.revision) return;
          this.fusionarModeloRemoto(ev.modelo, ev.revision);
          window.mostrarToast('info', ev.resumen || 'Diagrama actualizado por un colaborador', 2500);
        }
      }
    },

    _copiar(valor) {
      return valor === undefined ? undefined : JSON.parse(JSON.stringify(valor));
    },

    _igual(a, b) {
      const ordenar = (v) => {
        if (Array.isArray(v)) return v.map(ordenar);
        if (v && typeof v === 'object') return Object.fromEntries(
          Object.keys(v).sort().map(k => [k, ordenar(v[k])])
        );
        return v;
      };
      return JSON.stringify(ordenar(a)) === JSON.stringify(ordenar(b));
    },

    _fusionarTres(base, local, remoto) {
      const fusionado = this._copiar(remoto);
      const conflictos = [];
      for (const grupo of ['clases', 'relaciones', 'notas']) {
        const mapa = m => new Map((m?.[grupo] || []).map(e => [e.id, e]));
        const b = mapa(base), l = mapa(local), r = mapa(remoto);
        const ids = new Set([...r.keys(), ...l.keys(), ...b.keys()]);
        fusionado[grupo] = [];
        for (const id of ids) {
          const antes = b.get(id), mio = l.get(id), suyo = r.get(id);
          let valor = suyo;
          if (!this._igual(mio, antes)) {
            valor = mio;
            if (!this._igual(suyo, antes) && !this._igual(mio, suyo)) {
              conflictos.push({ grupo, id, local: this._copiar(mio), remoto: this._copiar(suyo) });
            }
          }
          if (valor !== undefined) fusionado[grupo].push(this._copiar(valor));
        }
      }
      if (!this._igual(local.metadatos, base.metadatos)) {
        fusionado.metadatos = this._copiar(local.metadatos);
        if (!this._igual(remoto.metadatos, base.metadatos) && !this._igual(local.metadatos, remoto.metadatos)) {
          conflictos.push({ grupo: 'metadatos', id: 'metadatos', local: this._copiar(local.metadatos), remoto: this._copiar(remoto.metadatos) });
        }
      }
      return { modelo: fusionado, conflictos };
    },

    _fusionarConfirmacion(enviado, local, confirmado) {
      // Una respuesta exitosa no es una edición ajena. El servidor puede completar
      // defaults/normalizar miembros: reaplica solo los cambios posteriores al envío.
      const aplicar = (base, mio, ack) => {
        if (this._igual(base, mio)) return this._copiar(ack);
        if (!base || !mio || !ack || typeof base !== 'object' || typeof mio !== 'object' ||
            typeof ack !== 'object' || [base,mio,ack].some(Array.isArray)) return this._copiar(mio);
        const resultado = {};
        for (const k of new Set([...Object.keys(base),...Object.keys(mio),...Object.keys(ack)])) {
          const valor = aplicar(base[k],mio[k],ack[k]);
          if (valor !== undefined) resultado[k] = valor;
        }
        return resultado;
      };
      const modelo = aplicar(enviado,local,confirmado);
      for (const grupo of ['clases','relaciones','notas']) {
        const b = new Map((enviado[grupo] || []).map(e => [e.id,e]));
        const l = new Map((local[grupo] || []).map(e => [e.id,e]));
        const a = new Map((confirmado[grupo] || []).map(e => [e.id,e]));
        modelo[grupo] = [];
        for (const id of new Set([...l.keys(),...a.keys()])) {
          const valor = aplicar(b.get(id),l.get(id),a.get(id));
          if (valor !== undefined) modelo[grupo].push(valor);
        }
      }
      return modelo;
    },

    fusionarModeloRemoto(modeloRemoto, revisionRemota) {
      if (!modeloRemoto || !Number.isInteger(revisionRemota) || revisionRemota <= this.revision) return;
      const base = this.modeloBase || this._copiar(this.modelo);
      const resultado = this._fusionarTres(base, this.modelo, modeloRemoto);
      this.modeloBase = this._copiar(modeloRemoto);
      this.modelo = resultado.modelo;
      if (this._seleccionActual().some(x => !this._elemento(x.tipo, x.id))) this._fijarSeleccion(this._seleccionActual());
      this.revision = revisionRemota;
      this.historialAtras = [];
      this.historialAdelante = [];
      for (const c of resultado.conflictos) {
        const idx = this.conflictosEdicion.findIndex(x => x.grupo === c.grupo && x.id === c.id);
        if (idx < 0) this.conflictosEdicion.push(c);
        else this.conflictosEdicion[idx] = c;
      }
      this.cambiosSinGuardar = !this._igual(this.modelo, this.modeloBase);
      if (this.conflictosEdicion.length) {
        this.estadoGuardado = 'Conflicto: elige qué conservar';
        clearTimeout(this._timerGuardado);
      } else if (this.cambiosSinGuardar) {
        this.programarGuardado('Cambios locales fusionados');
      }
    },

    resolverConflictos(conservarLocal) {
      if (!conservarLocal) {
        for (const c of this.conflictosEdicion) {
          if (c.grupo === 'metadatos') {
            this.modelo.metadatos = this._copiar(this.modeloBase.metadatos);
          } else {
            const remoto = (this.modeloBase[c.grupo] || []).find(e => e.id === c.id);
            this.modelo[c.grupo] = (this.modelo[c.grupo] || []).filter(e => e.id !== c.id);
            if (remoto) this.modelo[c.grupo].push(this._copiar(remoto));
          }
        }
      }
      this.conflictosEdicion = [];
      this.cambiosSinGuardar = !this._igual(this.modelo, this.modeloBase);
      if (this.cambiosSinGuardar) this.programarGuardado('Resolución de conflicto');
      else this.estadoGuardado = 'Sincronizado';
    },

    async resincronizar() {
      try {
        const res = await fetch(this.rutasApi.urlModelo, { cache: 'no-store' });
        if (!res.ok) return;
        const datos = await res.json();
        this.fusionarModeloRemoto(datos.modelo, datos.revision);
        this.bloqueos = datos.bloqueos || {};
        this.validacion = datos.validacion;
        if (typeof datos.puede_editar === 'boolean') {
          this.puedeEditar = datos.puede_editar;
          if (!this.puedeEditar) this.cancelarGesto();
        }
      } catch (_) {}
    },


    colorColaborador(usuarioId, colorExplicito = '') {
      if (colorExplicito) return colorExplicito;
      const conectado = (this.conectados || []).find(p => String(p.usuario_id) === String(usuarioId));
      if (conectado?.color) return conectado.color;
      const paleta = ['#2563EB', '#059669', '#D97706', '#DC2626', '#7C3AED', '#0891B2', '#DB2777', '#4F46E5'];
      let h = 0;
      const s = String(usuarioId || '0');
      for (let i = 0; i < s.length; i++) h = ((h * 31) + s.charCodeAt(i)) >>> 0;
      return paleta[h % paleta.length];
    },

    limpiarCursoresInactivos() {
      const limite = Date.now() - 25000;
      const actuales = this.cursoresRemotos || {};
      let cambio = false;
      const vigentes = {};
      for (const [uid, cur] of Object.entries(actuales)) {
        if (!cur.vistoEn || cur.vistoEn >= limite) vigentes[uid] = cur;
        else cambio = true;
      }
      if (cambio) this.cursoresRemotos = vigentes;
    },

    bloqueoDeOtro(elementoId) {
      const b = this.bloqueos[elementoId];
      if (!b || String(b.usuario_id) === String(this.usuarioActual.id)) return null;
      return { ...b, color: this.colorColaborador(b.usuario_id, b.color) };
    },

    bloqueoActivoDeUsuario(usuarioId) {
      for (const [elemId, b] of Object.entries(this.bloqueos || {})) {
        if (String(b?.usuario_id) !== String(usuarioId)) continue;
        const cls = (this.modelo.clases || []).find(c => c.id === elemId);
        if (cls) return `Editando «${cls.nombre}»`;
        const nota = (this.modelo.notas || []).find(n => n.id === elemId);
        if (nota) return 'Editando nota';
      }
      return '';
    },

    puedeEditarElemento(elementoId) {
      return this.puedeEditar && !this.bloqueoDeOtro(elementoId);
    },

    // --- Selección y herramientas ---
    seleccionarHerramienta(h) {
      this.cancelarGesto();
      this.herramienta = h;
      this.origenRelacionId = null;
    },

    _seleccionActual() {
      if (this.seleccionMultiple.length) return this.seleccionMultiple;
      return this.seleccionadoId ? [{tipo: this.tipoSeleccion, id: this.seleccionadoId}] : [];
    },

    estaSeleccionado(id) {
      return this._seleccionActual().some(e => e.id === id);
    },

    _elemento(tipo, id) {
      const grupo = {clase: 'clases', nota: 'notas', relacion: 'relaciones'}[tipo];
      return grupo ? this.modelo[grupo].find(e => e.id === id) : null;
    },

    _fijarSeleccion(items) {
      const anterior = this._seleccionActual();
      const siguiente = items.filter((e, i) => this._elemento(e.tipo, e.id) &&
        items.findIndex(x => x.id === e.id) === i);
      if (this.puedeEditar) {
        anterior.filter(e => !siguiente.some(f => f.id === e.id)).forEach(e =>
          this.enviarWs({tipo: 'UNLOCK_ELEMENT', elemento_id: e.id}));
        siguiente.filter(e => !anterior.some(f => f.id === e.id) && this.puedeEditarElemento(e.id)).forEach(e =>
          this.enviarWs({tipo: 'LOCK_ELEMENT', elemento_id: e.id}));
      }
      this.seleccionMultiple = siguiente;
      this.tipoSeleccion = siguiente.length === 1 ? siguiente[0].tipo : siguiente.length ? 'grupo' : null;
      this.seleccionadoId = siguiente.length === 1 ? siguiente[0].id : null;
    },

    seleccionarElemento(tipo, id) {
      this._fijarSeleccion([{tipo, id}]);
    },

    limpiarSeleccion() {
      this._fijarSeleccion([]);
    },

    alternarSeleccion(tipo, id) {
      const seleccion = this._seleccionActual();
      this._fijarSeleccion(this.estaSeleccionado(id) ?
        seleccion.filter(e => e.id !== id) : [...seleccion, {tipo, id}]);
    },

    seleccionarTodo() {
      this._fijarSeleccion([
        ...this.modelo.clases.map(c => ({tipo: 'clase', id: c.id})),
        ...this.modelo.notas.map(n => ({tipo: 'nota', id: n.id})),
      ]);
    },

    enfocarElemento(id) {
      const cls = this._elemento('clase', id);
      const nota = this._elemento('nota', id);
      const item = cls || nota;
      if (item) {
        this.seleccionarElemento(cls ? 'clase' : 'nota', id);
        const rect = this.$refs.zonaLienzo.getBoundingClientRect();
        this.panX = rect.width / 2 - (item.x + (item.ancho || 230) / 2) * this.zoom;
        this.panY = rect.height / 2 - (item.y + (cls ? this.altoClase(item) : item.alto || 90) / 2) * this.zoom;
        return;
      }
      if (this._elemento('relacion', id)) this.seleccionarElemento('relacion', id);
    },

    claseActual() {
      return this.modelo.clases.find((c) => c.id === this.seleccionadoId) || null;
    },

    relacionActual() {
      return this.modelo.relaciones.find((r) => r.id === this.seleccionadoId) || null;
    },

    notaActual() {
      return this.modelo.notas.find((n) => n.id === this.seleccionadoId) || null;
    },

    nombreClase(id) {
      const c = this.modelo.clases.find((x) => x.id === id);
      return c ? c.nombre : '?';
    },

    // --- Geometría UML 2.5 ---
    altoCabecera(c) {
      return (c.tipo_elemento !== 'clase' || c.estereotipo) ? 42 : 32;
    },

    altoClase(c) {
      const extraNuevo = this.edicionInline?.esNuevo && this.edicionInline.claseId === c?.id ? 20 : 0;
      if (!extraNuevo && typeof document !== 'undefined' && typeof document.querySelector === 'function' && c && c.id) {
        const nodo = document.querySelector(`.uml-nodo[data-clase-id="${c.id}"]`);
        if (nodo && nodo.offsetHeight > 40) return nodo.offsetHeight;
      }
      const cab = this.altoCabecera(c);
      if (c.tipo_elemento === 'enumeracion') {
        return Math.max(88, cab + Math.max(1, (c.valores_enum || []).length) * 18 + 16 + extraNuevo);
      }
      const atrs = Math.max(1, (c.atributos || []).length) * 17;
      const mets = Math.max(1, (c.metodos || []).length) * 17;
      return Math.max(106, cab + atrs + mets + 26 + extraNuevo);
    },

    lineaMetodos(c) {
      return this.altoCabecera(c) + Math.max(1, (c.atributos || []).length) * 17 + 12;
    },

    colorCabecera(tipo) {
      if (tipo === 'interfaz') return 'var(--color-exito-suave)';
      if (tipo === 'abstracta') return 'var(--color-aviso-suave)';
      if (tipo === 'enumeracion') return 'var(--color-acento-suave)';
      return 'var(--color-primario-suave)';
    },

    firmaMetodo(m) {
      const ps = (m.parametros || []).map((p) => `${p.nombre}: ${p.tipo}`).join(', ');
      return `${m.visibilidad || '+'} ${m.nombre}(${ps}): ${m.tipo_retorno || 'void'}`;
    },

    puertosClase(c) {
      const w = this.anchoVisual(c);
      const h = this.altoClase(c);
      return [
        { lado: 'n', x: w / 2, y: 0 },
        { lado: 's', x: w / 2, y: h },
        { lado: 'e', x: w, y: h / 2 },
        { lado: 'o', x: 0, y: h / 2 },
      ];
    },

    _puntoBorde(rect, tx, ty) {
      const cx = rect.x + rect.w / 2;
      const cy = rect.y + rect.h / 2;
      const dx = tx - cx;
      const dy = ty - cy;
      if (dx === 0 && dy === 0) return { x: cx, y: cy };
      const sx = dx !== 0 ? (rect.w / 2) / Math.abs(dx) : Infinity;
      const sy = dy !== 0 ? (rect.h / 2) / Math.abs(dy) : Infinity;
      const t = Math.min(sx, sy);
      return { x: cx + dx * t, y: cy + dy * t };
    },

    _offsetParalela(r) {
      const clave = (rel) => [rel.origen_id, rel.destino_id].sort().join('::');
      const grupo = this.modelo.relaciones.filter((x) => clave(x) === clave(r));
      if (grupo.length <= 1) return 0;
      const idx = grupo.findIndex((x) => x.id === r.id);
      return (idx - (grupo.length - 1) / 2) * 24;
    },

    _rectClase(c) {
      return { ...this.posicionVisual(c), w: this.anchoVisual(c), h: this.altoClase(c) };
    },

    _segmentoCruzaRect(ax, ay, bx, by, r, pad = 10) {
      const minX = Math.min(ax, bx);
      const maxX = Math.max(ax, bx);
      const minY = Math.min(ay, by);
      const maxY = Math.max(ay, by);
      const rx1 = r.x - pad;
      const ry1 = r.y - pad;
      const rx2 = r.x + r.w + pad;
      const ry2 = r.y + r.h + pad;
      if (Math.abs(ay - by) < 0.5) {
        return ay > ry1 && ay < ry2 && maxX > rx1 && minX < rx2;
      }
      if (Math.abs(ax - bx) < 0.5) {
        return ax > rx1 && ax < rx2 && maxY > ry1 && minY < ry2;
      }
      return false;
    },

    _rutaCruzaObstaculos(puntos, ignorarIds) {
      const obstaculos = [];
      for (const c of this.modelo.clases || []) {
        if (ignorarIds.has(c.id)) continue;
        const r = this._rectClase(c);
        for (let i = 0; i < puntos.length - 1; i++) {
          if (this._segmentoCruzaRect(puntos[i][0], puntos[i][1], puntos[i + 1][0], puntos[i + 1][1], r)) {
            obstaculos.push(r);
            break;
          }
        }
      }
      return obstaculos;
    },

    _esVertical(r1, r2) {
      if (r2.y >= r1.y + r1.h + 18 || r1.y >= r2.y + r2.h + 18) return true;
      if (r2.x >= r1.x + r1.w + 18 || r1.x >= r2.x + r2.w + 18) return false;
      const dx = (r2.x + r2.w / 2) - (r1.x + r1.w / 2);
      const dy = (r2.y + r2.h / 2) - (r1.y + r1.h / 2);
      return Math.abs(dy) > Math.abs(dx);
    },

    _offsetPuertoLado(r, claseId, lado) {
      const hermanos = (this.modelo.relaciones || []).filter((rel) => {
        if (rel.origen_id === rel.destino_id) return false;
        if (rel.origen_id !== claseId && rel.destino_id !== claseId) return false;
        const otroId = rel.origen_id === claseId ? rel.destino_id : rel.origen_id;
        const c1 = this.modelo.clases.find((c) => c.id === claseId);
        const c2 = this.modelo.clases.find((c) => c.id === otroId);
        if (!c1 || !c2) return false;
        const r1 = this._rectClase(c1);
        const r2 = this._rectClase(c2);
        const dx = (r2.x + r2.w / 2) - (r1.x + r1.w / 2);
        const dy = (r2.y + r2.h / 2) - (r1.y + r1.h / 2);
        const l = this._esVertical(r1, r2) ? (dy >= 0 ? 'S' : 'N') : (dx >= 0 ? 'E' : 'O');
        return l === lado;
      });
      if (hermanos.length <= 1) return 0;
      const coordOtro = (rel) => {
        const otroId = rel.origen_id === claseId ? rel.destino_id : rel.origen_id;
        const otro = this.modelo.clases.find((c) => c.id === otroId);
        if (!otro) return 0;
        const ro = this._rectClase(otro);
        return (lado === 'N' || lado === 'S') ? (ro.x + ro.w / 2) : (ro.y + ro.h / 2);
      };
      hermanos.sort((a, b) => coordOtro(a) - coordOtro(b) || String(a.id).localeCompare(String(b.id)));
      const idx = hermanos.findIndex((x) => x.id === r.id);
      if (idx < 0) return 0;
      const paso = Math.min(26, 96 / Math.max(1, hermanos.length - 1));
      return (idx - (hermanos.length - 1) / 2) * paso;
    },

    geomRel(r) {
      const o = this.modelo.clases.find((c) => c.id === r.origen_id);
      const d = this.modelo.clases.find((c) => c.id === r.destino_id);
      if (!o || !d) {
        return {
          path: '', x1: 0, y1: 0, x2: 0, y2: 0, mx: 0, my: 0,
          ox: 0, oy: 0, dx: 0, dy: 0, rox: 0, roy: 0, rdx: 0, rdy: 0,
          oxAnchor: 'start', dxAnchor: 'start',
        };
      }
      const ro = this._rectClase(o);
      const rd = this._rectClase(d);

      // Auto-relación (reflexiva): bucle ortogonal limpio en esquina superior derecha
      if (o.id === d.id) {
        const x1 = ro.x + ro.w;
        const y1 = ro.y + 24;
        const x2 = ro.x + ro.w - 36;
        const y2 = ro.y;
        const extX = x1 + 42;
        const extY = ro.y - 34;
        return {
          path: `M ${x1} ${y1} L ${extX} ${y1} L ${extX} ${extY} L ${x2} ${extY} L ${x2} ${y2}`,
          x1, y1, x2, y2,
          mx: extX, my: extY - 6,
          ox: x1 + 10, oy: y1 - 6, oxAnchor: 'start',
          dx: x2 - 8, dy: y2 - 12, dxAnchor: 'end',
          rox: x1 + 10, roy: y1 + 14,
          rdx: x2 - 8, rdy: y2 - 24,
        };
      }

      const off = this._offsetParalela(r);
      const ocx = ro.x + ro.w / 2;
      const ocy = ro.y + ro.h / 2;
      const dcx = rd.x + rd.w / 2;
      const dcy = rd.y + rd.h / 2;
      const adx = Math.abs(dcx - ocx);
      const ady = Math.abs(dcy - ocy);

      if (this.estiloLinea === 'recta') {
        const p1 = this._puntoBorde(ro, dcx, dcy);
        const p2 = this._puntoBorde(rd, ocx, ocy);
        const len = Math.hypot(p2.x - p1.x, p2.y - p1.y) || 1;
        const nx = -(p2.y - p1.y) / len * off;
        const ny = (p2.x - p1.x) / len * off;
        const x1 = p1.x + nx;
        const y1 = p1.y + ny;
        const x2 = p2.x + nx;
        const y2 = p2.y + ny;
        const izqADer = x2 >= x1;
        return {
          path: `M ${x1} ${y1} L ${x2} ${y2}`,
          x1, y1, x2, y2,
          mx: (x1 + x2) / 2, my: (y1 + y2) / 2,
          ox: x1 + (x2 - x1) * 0.14, oy: y1 + (y2 - y1) * 0.14 - 6, oxAnchor: izqADer ? 'start' : 'end',
          dx: x1 + (x2 - x1) * 0.86, dy: y1 + (y2 - y1) * 0.86 - 6, dxAnchor: izqADer ? 'end' : 'start',
          rox: x1 + (x2 - x1) * 0.14, roy: y1 + (y2 - y1) * 0.14 + 14,
          rdx: x1 + (x2 - x1) * 0.86, rdy: y1 + (y2 - y1) * 0.86 + 14,
        };
      }

      // Enrutamiento ortogonal estilo draw.io con puertos distribuidos y esquiva de obstáculos
      const ignorar = new Set([o.id, d.id]);
      let x1, y1, x2, y2, path, mx, my, ox, oy, dx, dy, oxAnchor = 'start', dxAnchor = 'start';
      const horizontal = !this._esVertical(ro, rd);

      if (horizontal) {
        const izqADer = dcx >= ocx;
        const ladoO = izqADer ? 'E' : 'O';
        const ladoD = izqADer ? 'O' : 'E';
        const offO = off || this._offsetPuertoLado(r, o.id, ladoO);
        const offD = off || this._offsetPuertoLado(r, d.id, ladoD);
        x1 = izqADer ? ro.x + ro.w : ro.x;
        x2 = izqADer ? rd.x : rd.x + rd.w;
        y1 = Math.max(ro.y + 18, Math.min(ro.y + ro.h - 18, ocy + offO));
        y2 = Math.max(rd.y + 18, Math.min(rd.y + rd.h - 18, dcy + offD));
        const midX = (x1 + x2) / 2 + off * 0.35;
        const ptsBase = [[x1, y1], [midX, y1], [midX, y2], [x2, y2]];
        const obs = this._rutaCruzaObstaculos(ptsBase, ignorar);

        if (obs.length > 0) {
          // Rodea limpiamente por arriba o abajo del obstáculo usando puertos N/S para evitar cruzar cajas
          const topObs = Math.min(ro.y, rd.y, ...obs.map((b) => b.y));
          const botObs = Math.max(ro.y + ro.h, rd.y + rd.h, ...obs.map((b) => b.y + b.h));
          const corrArriba = topObs - 34;
          const corrAbajo = botObs + 34;
          const usarArriba = Math.abs(ocy - corrArriba) + Math.abs(dcy - corrArriba) <= Math.abs(ocy - corrAbajo) + Math.abs(dcy - corrAbajo);
          const corrY = usarArriba ? corrArriba : corrAbajo;
          x1 = ocx;
          y1 = usarArriba ? ro.y : ro.y + ro.h;
          x2 = dcx;
          y2 = usarArriba ? rd.y : rd.y + rd.h;
          path = `M ${x1} ${y1} L ${x1} ${corrY} L ${x2} ${corrY} L ${x2} ${y2}`;
          mx = (x1 + x2) / 2;
          my = corrY;
          ox = x1 + 9; oy = usarArriba ? y1 - 8 : y1 + 16; oxAnchor = 'start';
          dx = x2 + 9; dy = usarArriba ? y2 - 8 : y2 + 16; dxAnchor = 'start';
        } else {
          path = `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`;
          mx = midX;
          my = (y1 + y2) / 2;
          const dir = izqADer ? 1 : -1;
          ox = x1 + dir * 10; oy = y1 - 7; oxAnchor = izqADer ? 'start' : 'end';
          dx = x2 - dir * 10; dy = y2 - 7; dxAnchor = izqADer ? 'end' : 'start';
        }
      } else {
        const arribaAbajo = dcy >= ocy;
        const ladoO = arribaAbajo ? 'S' : 'N';
        const ladoD = arribaAbajo ? 'N' : 'S';
        const offO = off || this._offsetPuertoLado(r, o.id, ladoO);
        const offD = off || this._offsetPuertoLado(r, d.id, ladoD);
        y1 = arribaAbajo ? ro.y + ro.h : ro.y;
        y2 = arribaAbajo ? rd.y : rd.y + rd.h;
        x1 = Math.max(ro.x + 22, Math.min(ro.x + ro.w - 22, ocx + offO));
        x2 = Math.max(rd.x + 22, Math.min(rd.x + rd.w - 22, dcx + offD));
        const midY = (y1 + y2) / 2 + off * 0.35;
        const ptsBase = [[x1, y1], [x1, midY], [x2, midY], [x2, y2]];
        const obs = this._rutaCruzaObstaculos(ptsBase, ignorar);

        if (obs.length > 0) {
          const izqObs = Math.min(ro.x, rd.x, ...obs.map((b) => b.x));
          const derObs = Math.max(ro.x + ro.w, rd.x + rd.w, ...obs.map((b) => b.x + b.w));
          const corrIzq = izqObs - 36;
          const corrDer = derObs + 36;
          const usarIzq = Math.abs(ocx - corrIzq) + Math.abs(dcx - corrIzq) <= Math.abs(ocx - corrDer) + Math.abs(dcx - corrDer);
          const corrX = usarIzq ? corrIzq : corrDer;
          x1 = usarIzq ? ro.x : ro.x + ro.w;
          y1 = ocy;
          x2 = usarIzq ? rd.x : rd.x + rd.w;
          y2 = dcy;
          path = `M ${x1} ${y1} L ${corrX} ${y1} L ${corrX} ${y2} L ${x2} ${y2}`;
          mx = corrX;
          my = (y1 + y2) / 2;
          const dir = usarIzq ? -1 : 1;
          ox = x1 + dir * 10; oy = y1 - 7; oxAnchor = usarIzq ? 'end' : 'start';
          dx = x2 + dir * 10; dy = y2 - 7; dxAnchor = usarIzq ? 'end' : 'start';
        } else {
          path = `M ${x1} ${y1} L ${x1} ${midY} L ${x2} ${midY} L ${x2} ${y2}`;
          mx = (x1 + x2) / 2;
          my = midY;
          const dir = arribaAbajo ? 1 : -1;
          ox = x1 + 9; oy = y1 + (dir > 0 ? 16 : -8); oxAnchor = 'start';
          dx = x2 + 9; dy = y2 + (dir > 0 ? -8 : 16); dxAnchor = 'start';
        }
      }
      return {
        path, x1, y1, x2, y2, mx, my, ox, oy, dx, dy, oxAnchor, dxAnchor,
        rox: ox, roy: oy + 14,
        rdx: dx, rdy: dy + 14,
      };
    },

    geomNota(n) {
      const c = this._elemento('clase', n.conectada_a_id);
      if (!c) return null;
      const nc = {...this.posicionVisual(n), w: n.ancho || 210, h: n.alto || 90};
      const cc = {...this.posicionVisual(c), w: this.anchoVisual(c), h: this.altoClase(c)};
      const a = this._puntoBorde(nc, cc.x + cc.w / 2, cc.y + cc.h / 2);
      const b = this._puntoBorde(cc, nc.x + nc.w / 2, nc.y + nc.h / 2);
      return {x1: a.x, y1: a.y, x2: b.x, y2: b.y};
    },

    geomAsoc(r) {
      if (!r.clase_asociativa_id) return null;
      const c = this.modelo.clases.find((x) => x.id === r.clase_asociativa_id);
      if (!c) return null;
      const p = this.posicionVisual(c); return { x: p.x + this.anchoVisual(c) / 2, y: p.y };
    },

    renderizarCapaSvg() {
      // Construye relaciones, línea borrador y cursores directamente con DOM SVG
      // (evita <template x-for> dentro de <svg>, incompatible con el parser HTML5).
      const capa = this.$refs && this.$refs.capaSvg;
      if (!capa || typeof document === 'undefined' || typeof document.createElementNS !== 'function') return;
      const NS = 'http://www.w3.org/2000/svg';
      const crear = (tag, attrs = {}, texto = null) => {
        const el = document.createElementNS(NS, tag);
        for (const [k, v] of Object.entries(attrs)) {
          if (v !== null && v !== undefined && v !== '') el.setAttribute(k, String(v));
        }
        if (texto !== null && texto !== undefined) el.textContent = String(texto);
        return el;
      };

      // Leer dependencias reactivas explícitamente para que x-effect vuelva a renderizar al mover/editar.
      const clases = this.modelo.clases || [];
      clases.forEach((c) => {
        const p = this.posicionVisual(c);
        void p.x; void p.y; void this.anchoVisual(c);
        void (c.atributos || []).length; void (c.metodos || []).length;
      });
      const relaciones = this.modelo.relaciones || [];
      const selId = this.seleccionadoId;
      void this.estiloLinea;
      void this.arrastrando;
      void this.redimensionando;
      const borrador = this.conexionBorrador;

      const frag = document.createDocumentFragment();

      relaciones.forEach((r) => {
        const g = this.geomRel(r);
        const sel = selId === r.id;
        const grupo = crear('g', { style: 'cursor:pointer;pointer-events:auto;' });
        grupo.addEventListener('pointerdown', (ev) => {
          if (typeof this._quierePan === 'function' && this._quierePan(ev)) {
            ev.stopPropagation();
            this.iniciarPan(ev, true);
          }
        });
        grupo.addEventListener('click', (ev) => {
          ev.stopPropagation();
          if (this.herramienta !== 'mano' && !this.espacioPulsado) {
            this.seleccionarElemento('relacion', r.id);
          }
        });
        grupo.addEventListener('dblclick', (ev) => {
          ev.stopPropagation();
          if (this.herramienta !== 'mano' && !this.espacioPulsado) {
            this.seleccionarElemento('relacion', r.id);
            window.dispatchEvent(new CustomEvent('editar-relacion-uml', { detail: { id: r.id } }));
          }
        });

        grupo.appendChild(crear('path', {
          d: g.path, fill: 'none', stroke: 'transparent', 'stroke-width': 15,
        }));

        const trazo = sel ? 'var(--color-primario-hover)' : 'var(--color-texto-suave)';
        const suf = sel ? '-sel' : '';
        const markerEnd = (r.tipo === 'herencia' || r.tipo === 'realizacion')
          ? `url(#m-tri${suf})`
          : ((r.tipo === 'dirigida' || r.tipo === 'dependencia') ? `url(#m-flecha${suf})` : null);
        const markerStart = r.tipo === 'agregacion'
          ? `url(#m-agreg${suf})`
          : (r.tipo === 'composicion' ? `url(#m-comp${suf})` : null);

        grupo.appendChild(crear('path', {
          d: g.path,
          fill: 'none',
          'stroke-linejoin': 'round',
          stroke: trazo,
          'stroke-width': sel ? 2.6 : 1.8,
          'stroke-dasharray': (r.tipo === 'dependencia' || r.tipo === 'realizacion') ? '6,4' : null,
          'marker-end': markerEnd,
          'marker-start': markerStart,
        }));

        if (r.etiqueta) {
          const wEtiq = Math.max(48, String(r.etiqueta).length * 7.2 + 16);
          grupo.appendChild(crear('rect', {
            x: g.mx - wEtiq / 2, y: g.my - 19, width: wEtiq, height: 18, rx: 9,
            fill: 'var(--color-superficie)', stroke: sel ? 'var(--color-primario)' : 'var(--color-borde-fuerte)', 'stroke-width': 1,
          }));
          grupo.appendChild(crear('text', {
            x: g.mx, y: g.my - 7, 'text-anchor': 'middle', 'font-size': 10.5, 'font-weight': 600,
            fill: 'var(--color-texto)',
          }, r.etiqueta));
        }

        if (r.multiplicidad_origen) {
          grupo.appendChild(crear('text', {
            x: g.ox, y: g.oy, 'text-anchor': g.oxAnchor || 'start', 'font-size': 11, 'font-weight': 700,
            'font-family': 'var(--fuente-mono)', fill: 'var(--color-primario-hover)',
          }, r.multiplicidad_origen));
        }
        if (r.multiplicidad_destino) {
          grupo.appendChild(crear('text', {
            x: g.dx, y: g.dy, 'text-anchor': g.dxAnchor || 'start', 'font-size': 11, 'font-weight': 700,
            'font-family': 'var(--fuente-mono)', fill: 'var(--color-primario-hover)',
          }, r.multiplicidad_destino));
        }
        if (r.rol_origen) {
          grupo.appendChild(crear('text', {
            x: g.rox, y: g.roy, 'text-anchor': g.oxAnchor || 'start', 'font-size': 10, 'font-style': 'italic', fill: 'var(--color-texto-suave)',
          }, `+${r.rol_origen}`));
        }
        if (r.rol_destino) {
          grupo.appendChild(crear('text', {
            x: g.rdx, y: g.rdy, 'text-anchor': g.dxAnchor || 'start', 'font-size': 10, 'font-style': 'italic', fill: 'var(--color-texto-suave)',
          }, `+${r.rol_destino}`));
        }

        const asoc = this.geomAsoc(r);
        if (r.clase_asociativa_id && asoc) {
          grupo.appendChild(crear('line', {
            x1: g.mx, y1: g.my, x2: asoc.x, y2: asoc.y,
            stroke: 'var(--color-texto-suave)', 'stroke-width': 1.5, 'stroke-dasharray': '5,4',
          }));
        }

        frag.appendChild(grupo);
      });

      for (const n of this.modelo.notas || []) {
        const g = this.geomNota(n);
        if (g) frag.appendChild(crear('line', {...g, stroke: 'var(--color-texto-suave)', 'stroke-width': 1.4,
          'stroke-dasharray': '5,4', 'pointer-events': 'none'}));
      }

      if (borrador) {
        frag.appendChild(crear('line', {
          x1: borrador.x1, y1: borrador.y1, x2: borrador.x2, y2: borrador.y2,
          stroke: 'var(--color-primario-hover)', 'stroke-width': 2.2, 'stroke-dasharray': '6,4',
          'marker-end': 'url(#m-flecha-sel)', style: 'pointer-events:none;',
        }));
      }

      const vpIa = typeof this.vistaPreviaPropuestaIa === 'function' ? this.vistaPreviaPropuestaIa() : null;
      if (vpIa && Array.isArray(vpIa.relacionesNuevas)) {
        vpIa.relacionesNuevas.forEach((rel) => {
          frag.appendChild(crear('line', {
            x1: rel.x1, y1: rel.y1, x2: rel.x2, y2: rel.y2,
            stroke: '#34d399', 'stroke-width': 2.2, 'stroke-dasharray': '7,5', 'stroke-opacity': 0.9,
            style: 'pointer-events:none;',
          }));
          frag.appendChild(crear('text', {
            x: rel.mx, y: rel.my, 'text-anchor': 'middle', fill: '#10b981',
            'font-size': 11, 'font-weight': 700, style: 'pointer-events:none;',
          }, `✦ ${rel.etiqueta}`));
        });
      }

      capa.replaceChildren(frag);
    },

    // --- Operaciones de edición + Undo/Redo ---
    _registrarHistorial() {
      this.historialAtras.push(JSON.stringify(this.modelo));
      if (this.historialAtras.length > 40) this.historialAtras.shift();
      this.historialAdelante = [];
    },

    _historialPermitido(serializado) {
      const delta = this._deltaModelo(this.modelo, JSON.parse(serializado));
      const ids = ['clases','relaciones','notas'].flatMap(g => [...(delta[g]?.eliminar || []), ...(delta[g]?.guardar || []).map(e => e.id)]);
      if (ids.some(id => !this.puedeEditarElemento(id))) {
        window.mostrarToast('warning', 'No se puede cambiar un elemento bloqueado por otro colaborador.');
        return false;
      }
      return true;
    },

    deshacer() {
      if (!this.puedeEditar || this.historialAtras.length === 0 || !this._historialPermitido(this.historialAtras.at(-1))) return;
      this.historialAdelante.push(JSON.stringify(this.modelo));
      this.modelo = JSON.parse(this.historialAtras.pop());
      this._fijarSeleccion(this._seleccionActual());
      this.programarGuardado('Deshizo último cambio');
    },

    rehacer() {
      if (!this.puedeEditar || this.historialAdelante.length === 0 || !this._historialPermitido(this.historialAdelante.at(-1))) return;
      this.historialAtras.push(JSON.stringify(this.modelo));
      this.modelo = JSON.parse(this.historialAdelante.pop());
      this._fijarSeleccion(this._seleccionActual());
      this.programarGuardado('Rehizo cambio');
    },

    // --- Paleta visual tipo draw.io (búsqueda, drag-and-drop y patrones UML) ---
    coincidePaleta(etiqueta) {
      const q = (this.filtroPaleta || '').trim().toLowerCase();
      if (!q) return true;
      return String(etiqueta || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
        .includes(q.normalize('NFD').replace(/[\u0300-\u036f]/g, ''));
    },

    iniciarDragPaleta(ev, categoria, valor) {
      if (!this.puedeEditar) return;
      this.arrastrandoPaleta = true;
      ev.dataTransfer.effectAllowed = 'copy';
      ev.dataTransfer.setData('application/x-diagramador-uml', JSON.stringify({ categoria, valor }));
    },

    soltarDesdePaleta(ev) {
      this.arrastrandoPaleta = false;
      if (!this.puedeEditar) return;
      const crudo = ev.dataTransfer?.getData('application/x-diagramador-uml');
      if (!crudo) return;
      let datos;
      try { datos = JSON.parse(crudo); } catch (_) { return; }
      if (!datos || typeof datos !== 'object') return;
      const pt = this._coordsLienzo(ev);
      const x = this._ajustarValor(pt.x - (datos.categoria === 'nota' ? 105 : 115));
      const y = this._ajustarValor(pt.y - 40);
      if (datos.categoria === 'clase') this.agregarClase(datos.valor, x, y);
      else if (datos.categoria === 'nota') this.agregarNota(x, y);
      else if (datos.categoria === 'patron') this.insertarPatronUml(datos.valor, x, y);
    },

    agregarClase(tipo, xCustom = null, yCustom = null) {
      if (!['clase','interfaz','abstracta','enumeracion'].includes(tipo)) return;
      if (!this.puedeEditar) return;
      this._registrarHistorial();
      let idx = 1;
      const usados = new Set(this.modelo.clases.map(c => c.nombre.toLowerCase()));
      const id = 'cls_' + Math.random().toString(36).slice(2, 10);
      const col = this.modelo.clases.length % 3;
      const fila = Math.floor(this.modelo.clases.length / 3);
      const prefijos = { clase: 'Clase', interfaz: 'IServicio', abstracta: 'Base', enumeracion: 'Estado' };
      while (usados.has(((prefijos[tipo] || 'Clase') + idx).toLowerCase())) idx++;
      const punto = xCustom === null && yCustom === null ? this._posicionNueva(230, 140) : null;
      const nueva = {
        id,
        nombre: `${prefijos[tipo] || 'Clase'}${idx}`,
        tipo_elemento: tipo,
        estereotipo: tipo === 'interfaz' ? 'interface' : (tipo === 'enumeracion' ? 'enumeration' : ''),
        descripcion: '',
        x: xCustom ?? punto?.x ?? 70 + col * 280,
        y: yCustom ?? punto?.y ?? 60 + fila * 210,
        ancho: 230,
        alto: 140,
        atributos: [],
        metodos: [],
        valores_enum: [],
      };
      this.modelo.clases.push(nueva);
      this.seleccionarElemento('clase', id);
      this.programarGuardado(`Creó ${tipo} ${nueva.nombre}`);
    },

    agregarNota(xCustom = null, yCustom = null) {
      if (!this.puedeEditar) return;
      this._registrarHistorial();
      const id = 'not_' + Math.random().toString(36).slice(2, 10);
      const punto = xCustom === null && yCustom === null ? this._posicionNueva(210, 90) : null;
      this.modelo.notas.push({
        id,
        texto: 'Regla o nota aclaratoria…',
        x: xCustom ?? punto?.x ?? 80,
        y: yCustom ?? punto?.y ?? 360,
        ancho: 210,
        alto: 90,
        conectada_a_id: null,
      });
      this.seleccionarElemento('nota', id);
      this.programarGuardado('Agregó una nota UML');
    },

    insertarPatronUml(patron, xCustom = null, yCustom = null) {
      if (!this.puedeEditar) return;
      this._registrarHistorial();
      const sufijo = this.modelo.clases.length + 1;
      const bx = xCustom !== null ? xCustom : 80 + ((sufijo - 1) % 2) * 80;
      const by = yCustom !== null ? yCustom : 70 + Math.floor((sufijo - 1) / 2) * 210;
      const uid = (p) => p + '_' + Math.random().toString(36).slice(2, 9);
      const crearCls = (nombre, tipo, x, y, atributosExtra = []) => ({
        id: uid('cls'),
        nombre,
        tipo_elemento: tipo,
        estereotipo: tipo === 'interfaz' ? 'interface' : '',
        descripcion: '',
        x,
        y,
        ancho: 230,
        alto: 140,
        atributos: [
          { id: uid('atr'), nombre: 'id', tipo: 'UUID', visibilidad: '-', requerido: true, es_clave_primaria: true, es_estatico: false },
          ...atributosExtra.map(([n, t]) => ({ id: uid('atr'), nombre: n, tipo: t, visibilidad: '-', requerido: true, es_clave_primaria: false, es_estatico: false })),
        ],
        metodos: [],
        valores_enum: [],
      });

      if (patron === 'maestro_detalle') {
        const c1 = crearCls(`Maestro${sufijo}`, 'clase', bx, by, [['fecha', 'LocalDate'], ['total', 'BigDecimal']]);
        const c2 = crearCls(`Detalle${sufijo}`, 'clase', bx + 320, by, [['cantidad', 'Integer'], ['subtotal', 'BigDecimal']]);
        this.modelo.clases.push(c1, c2);
        this.modelo.relaciones.push({
          id: uid('rel'), origen_id: c1.id, destino_id: c2.id, tipo: 'composicion',
          etiqueta: 'contiene', multiplicidad_origen: '1', multiplicidad_destino: '1..*',
          rol_origen: 'cabecera', rol_destino: 'items', clase_asociativa_id: null,
        });
        this.seleccionarElemento('clase', c1.id);
        this.programarGuardado('Insertó patrón Maestro-Detalle');
      } else if (patron === 'herencia') {
        const base = crearCls(`EntidadBase${sufijo}`, 'abstracta', bx + 130, by, [['nombre', 'String']]);
        const hija = crearCls(`SubEntidad${sufijo}`, 'clase', bx + 130, by + 200, [['codigo', 'String']]);
        this.modelo.clases.push(base, hija);
        this.modelo.relaciones.push({
          id: uid('rel'), origen_id: hija.id, destino_id: base.id, tipo: 'herencia',
          etiqueta: '', multiplicidad_origen: '', multiplicidad_destino: '',
          rol_origen: '', rol_destino: '', clase_asociativa_id: null,
        });
        this.seleccionarElemento('clase', hija.id);
        this.programarGuardado('Insertó patrón Herencia');
      } else if (patron === 'interfaz_servicio') {
        const iface = crearCls(`IRepositorio${sufijo}`, 'interfaz', bx, by, []);
        iface.metodos.push({ id: uid('met'), nombre: 'procesar', tipo_retorno: 'Boolean', visibilidad: '+', es_estatico: false, es_abstracto: true, parametros: [], especificacion: null });
        const impl = crearCls(`RepositorioImpl${sufijo}`, 'clase', bx + 320, by, [['activo', 'Boolean']]);
        impl.metodos.push({ id: uid('met'), nombre: 'procesar', tipo_retorno: 'Boolean', visibilidad: '+', es_estatico: false, es_abstracto: false, parametros: [], especificacion: null });
        this.modelo.clases.push(iface, impl);
        this.modelo.relaciones.push({
          id: uid('rel'), origen_id: impl.id, destino_id: iface.id, tipo: 'realizacion',
          etiqueta: 'implementa', multiplicidad_origen: '', multiplicidad_destino: '',
          rol_origen: '', rol_destino: '', clase_asociativa_id: null,
        });
        this.seleccionarElemento('clase', impl.id);
        this.programarGuardado('Insertó patrón Interfaz + Servicio');
      } else if (patron === 'muchos_a_muchos') {
        const a = crearCls(`EntidadA${sufijo}`, 'clase', bx, by, [['nombre', 'String']]);
        const b = crearCls(`EntidadB${sufijo}`, 'clase', bx + 360, by, [['nombre', 'String']]);
        const asoc = crearCls(`Asignacion${sufijo}`, 'clase', bx + 180, by + 185, [['fecha', 'LocalDate']]);
        this.modelo.clases.push(a, b, asoc);
        this.modelo.relaciones.push({
          id: uid('rel'), origen_id: a.id, destino_id: b.id, tipo: 'asociacion',
          etiqueta: 'asocia', multiplicidad_origen: '0..*', multiplicidad_destino: '0..*',
          rol_origen: '', rol_destino: '', clase_asociativa_id: asoc.id,
        });
        this.seleccionarElemento('clase', asoc.id);
        this.programarGuardado('Insertó patrón M:N con clase asociativa');
      }
    },

    _crearRelacionEntre(origenId, destinoId, tipoRel) {
      if (!this.puedeEditar || !this._elemento('clase', origenId) || !this._elemento('clase', destinoId)) return;
      if (origenId === destinoId && ['herencia', 'realizacion'].includes(tipoRel)) {
        window.mostrarToast('warning', 'Una clase no puede heredar ni implementarse a sí misma.');
        return;
      }
      const existente = this.modelo.relaciones.find((r) => {
        if (r.tipo !== tipoRel) return false;
        const mismosExtremos = r.origen_id === origenId && r.destino_id === destinoId;
        const inversa = tipoRel === 'asociacion' && r.destino_id === origenId && r.origen_id === destinoId;
        const estructura = ['herencia', 'realizacion', 'dependencia'].includes(tipoRel);
        const sinDistincion = !String(r.rol_origen || '').trim() &&
          !String(r.rol_destino || '').trim() && !r.clase_asociativa_id;
        return (mismosExtremos || inversa) && (estructura || sinDistincion);
      });
      if (existente) {
        this.origenRelacionId = null;
        this.herramienta = 'seleccionar';
        this.seleccionarElemento('relacion', existente.id);
        window.mostrarToast('warning', 'La relación ya existe. Edítala o distingue su significado mediante roles distintos.');
        return;
      }
      this._registrarHistorial();
      const relId = 'rel_' + Math.random().toString(36).slice(2, 10);
      this.modelo.relaciones.push({
        id: relId,
        origen_id: origenId,
        destino_id: destinoId,
        tipo: tipoRel,
        etiqueta: '',
        multiplicidad_origen: ['herencia', 'realizacion', 'dependencia'].includes(tipoRel) ? '' : '1',
        multiplicidad_destino: ['herencia', 'realizacion', 'dependencia'].includes(tipoRel) ? '' : '0..*',
        rol_origen: '',
        rol_destino: '',
        clase_asociativa_id: null,
      });
      this.origenRelacionId = null;
      this.herramienta = 'seleccionar';
      this.seleccionarElemento('relacion', relId);
      this.programarGuardado(`Creó relación ${tipoRel}`);
    },

    clicClase(c, evento = null) {
      if (this.herramienta.startsWith('rel:') && this.puedeEditar) {
        const tipoRel = this.herramienta.replace('rel:', '');
        if (!this.origenRelacionId) {
          this.origenRelacionId = c.id;
          return;
        }
        this._crearRelacionEntre(this.origenRelacionId, c.id, tipoRel);
        return;
      }
      if (evento && (evento.shiftKey || evento.ctrlKey || evento.metaKey || this.estaSeleccionado(c.id) || this.herramienta === 'mano' || this.espacioPulsado)) return;
      this.seleccionarElemento('clase', c.id);
    },

    invertirRelacionActual() {
      const r = this.relacionActual();
      if (!r || !this.puedeEditarElemento(r.id)) return;
      this._registrarHistorial();
      [r.origen_id, r.destino_id] = [r.destino_id, r.origen_id];
      [r.multiplicidad_origen, r.multiplicidad_destino] = [r.multiplicidad_destino, r.multiplicidad_origen];
      [r.rol_origen, r.rol_destino] = [r.rol_destino, r.rol_origen];
      this.programarGuardado('Invirtió dirección de relación');
    },

    duplicarClaseActual() {
      const c = this.claseActual();
      if (!c || !this.puedeEditar) return;
      this._registrarHistorial();
      const copia = this._copiar(c);
      copia.id = 'cls_' + Math.random().toString(36).slice(2, 10);
      const base = c.nombre + 'Copia';
      const nombres = new Set(this.modelo.clases.map(x => x.nombre.toLowerCase()));
      copia.nombre = base;
      let sufijo = 2;
      while (nombres.has(copia.nombre.toLowerCase())) copia.nombre = base + sufijo++;
      copia.x = Math.round((c.x || 60) + 40);
      copia.y = Math.round((c.y || 60) + 40);
      copia.atributos = (copia.atributos || []).map((a) => ({ ...a, id: 'atr_' + Math.random().toString(36).slice(2, 9) }));
      copia.metodos = (copia.metodos || []).map((m) => ({ ...m, id: 'met_' + Math.random().toString(36).slice(2, 9) }));
      this.modelo.clases.push(copia);
      this.seleccionarElemento('clase', copia.id);
      this.programarGuardado(`Duplicó clase ${c.nombre}`);
    },

    autoOrdenar() {
      if (!this.puedeEditar || !this.modelo.clases.length) return;
      if (this.modelo.clases.some((c) => !this.puedeEditarElemento(c.id))) {
        window.mostrarToast('warning', 'Hay clases bloqueadas. Espera a que se liberen para reorganizar.');
        return;
      }

      // Algoritmo topológico jerárquico (BFS por grado/herencia + baricentro por nivel) para evitar cruces.
      const clases = this.modelo.clases;
      const porId = new Map(clases.map((c) => [c.id, c]));
      const dirigidos = new Map(clases.map((c) => [c.id, []]));
      const entradaDir = new Map(clases.map((c) => [c.id, 0]));
      const noDirigidos = new Map(clases.map((c) => [c.id, []]));
      const gradoTotal = new Map(clases.map((c) => [c.id, 0]));

      for (const r of this.modelo.relaciones || []) {
        if (!porId.has(r.origen_id) || !porId.has(r.destino_id) || r.origen_id === r.destino_id) continue;
        gradoTotal.set(r.origen_id, gradoTotal.get(r.origen_id) + 1);
        gradoTotal.set(r.destino_id, gradoTotal.get(r.destino_id) + 1);
        if (r.tipo === 'herencia' || r.tipo === 'realizacion') {
          if (!dirigidos.get(r.destino_id).includes(r.origen_id)) {
            dirigidos.get(r.destino_id).push(r.origen_id);
            entradaDir.set(r.origen_id, entradaDir.get(r.origen_id) + 1);
          }
        } else if (['composicion', 'agregacion', 'dirigida', 'dependencia'].includes(r.tipo)) {
          if (!dirigidos.get(r.origen_id).includes(r.destino_id)) {
            dirigidos.get(r.origen_id).push(r.destino_id);
            entradaDir.set(r.destino_id, entradaDir.get(r.destino_id) + 1);
          }
        } else {
          if (!noDirigidos.get(r.origen_id).includes(r.destino_id)) noDirigidos.get(r.origen_id).push(r.destino_id);
          if (!noDirigidos.get(r.destino_id).includes(r.origen_id)) noDirigidos.get(r.destino_id).push(r.origen_id);
        }
      }

      const niveles = new Map();
      const padres = new Map(clases.map((c) => [c.id, []]));
      const conectadas = clases.filter((c) => gradoTotal.get(c.id) > 0);
      const aisladas = clases.filter((c) => gradoTotal.get(c.id) === 0).sort((a, b) => a.nombre.localeCompare(b.nombre));

      const candidatas = [...conectadas].sort((a, b) => {
        const ra = entradaDir.get(a.id) === 0 && dirigidos.get(a.id).length > 0 ? 0 : 1;
        const rb = entradaDir.get(b.id) === 0 && dirigidos.get(b.id).length > 0 ? 0 : 1;
        return ra - rb || gradoTotal.get(b.id) - gradoTotal.get(a.id) || (a.y - b.y) || a.nombre.localeCompare(b.nombre);
      });

      // Separar componentes conexas para ubicar cada flujo limpio sin entrelazar componentes independientes.
      const componentes = [];
      for (const sem of candidatas) {
        if (niveles.has(sem.id)) continue;
        const comp = [];
        niveles.set(sem.id, 0);
        const cola = [sem.id];
        while (cola.length) {
          const id = cola.shift();
          comp.push(porId.get(id));
          const niv = niveles.get(id);
          const vecs = [...dirigidos.get(id), ...noDirigidos.get(id).filter((v) => !dirigidos.get(id).includes(v))];
          for (const v of vecs) {
            if (!niveles.has(v)) {
              niveles.set(v, niv + 1);
              padres.get(v).push(id);
              cola.push(v);
            } else if (niveles.get(v) === niv + 1 && !padres.get(v).includes(id)) {
              padres.get(v).push(id);
            }
          }
        }
        componentes.push(comp);
      }

      const sepX = 110;
      const sepY = 105;
      const posiciones = new Map();
      let baseCompX = 80;
      let maxYGlobal = 70;

      for (const comp of componentes) {
        const porNivel = new Map();
        for (const c of comp) {
          const n = niveles.get(c.id) || 0;
          if (!porNivel.has(n)) porNivel.set(n, []);
          porNivel.get(n).push(c);
        }
        const clavesNivel = [...porNivel.keys()].sort((a, b) => a - b);
        const centroX = new Map();
        const filasOrdenadas = new Map();
        const anchosFila = new Map();

        for (const n of clavesNivel) {
          const fila = [...porNivel.get(n)];
          if (n === 0) {
            fila.sort((a, b) => gradoTotal.get(b.id) - gradoTotal.get(a.id) || (a.x - b.x) || a.nombre.localeCompare(b.nombre));
          } else {
            const bary = (c) => {
              const ps = padres.get(c.id).filter((pid) => centroX.has(pid));
              if (!ps.length) return c.x || 0;
              return ps.reduce((s, pid) => s + centroX.get(pid), 0) / ps.length;
            };
            fila.sort((a, b) => bary(a) - bary(b) || (a.x - b.x) || a.nombre.localeCompare(b.nombre));
          }
          filasOrdenadas.set(n, fila);
          const anchoFila = fila.reduce((s, c) => s + this.anchoVisual(c), 0) + sepX * Math.max(0, fila.length - 1);
          anchosFila.set(n, anchoFila);
          let cxTmp = 0;
          for (const c of fila) {
            const w = this.anchoVisual(c);
            centroX.set(c.id, cxTmp + w / 2);
            cxTmp += w + sepX;
          }
        }

        const anchoComp = Math.max(...anchosFila.values(), 260);
        let cursorY = 70;
        for (const n of clavesNivel) {
          const fila = filasOrdenadas.get(n);
          const altoFila = Math.max(...fila.map((c) => this.altoClase(c)), 120);
          const todosConPadreUnico = n > 0 && fila.every((c) => padres.get(c.id).length === 1 && centroX.has(padres.get(c.id)[0]));

          if (todosConPadreUnico && fila.length < (filasOrdenadas.get(n - 1)?.length || 0)) {
            const items = fila.map((c) => {
              const w = this.anchoVisual(c);
              const px = centroX.get(padres.get(c.id)[0]);
              return { c, x: Math.round(px - w / 2), w };
            }).sort((a, b) => a.x - b.x);
            for (let i = 1; i < items.length; i++) {
              const minReq = items[i - 1].x + items[i - 1].w + sepX;
              if (items[i].x < minReq) items[i].x = minReq;
            }
            for (const it of items) {
              const xf = Math.max(baseCompX, it.x);
              posiciones.set(it.c.id, { x: xf, y: Math.round(cursorY) });
              centroX.set(it.c.id, xf + it.w / 2);
            }
          } else {
            let cursorX = baseCompX + Math.max(0, (anchoComp - anchosFila.get(n)) / 2);
            for (const c of fila) {
              const w = this.anchoVisual(c);
              const xf = Math.round(cursorX);
              posiciones.set(c.id, { x: xf, y: Math.round(cursorY) });
              centroX.set(c.id, xf + w / 2);
              cursorX += w + sepX;
            }
          }
          cursorY += altoFila + sepY;
          maxYGlobal = Math.max(maxYGlobal, cursorY);
        }
        baseCompX += anchoComp + 160;
      }

      // Clases aisladas en una fila ordenada debajo de las componentes conectadas
      if (aisladas.length) {
        let ax = 80;
        const ay = Math.round(componentes.length ? maxYGlobal + 20 : 70);
        for (const c of aisladas) {
          posiciones.set(c.id, { x: Math.round(ax), y: ay });
          ax += this.anchoVisual(c) + sepX;
        }
      }

      const cambio = clases.some((c) => {
        const p = posiciones.get(c.id);
        return p && (c.x !== p.x || c.y !== p.y);
      });
      if (cambio) {
        this._registrarHistorial();
        clases.forEach((c) => {
          const p = posiciones.get(c.id);
          if (p) { c.x = p.x; c.y = p.y; }
        });
        this.programarGuardado('Reorganizó el flujo del lienzo sin cruces');
      }
      this.ajustarVista();
    },

    ajustarVista() {
      const cajas = [
        ...this.modelo.clases.map(c => ({x: c.x, y: c.y, w: this.anchoVisual(c), h: this.altoClase(c)})),
        ...this.modelo.notas.map(n => ({x: n.x, y: n.y, w: n.ancho || 210, h: n.alto || 90})),
      ];
      const rect = this.$refs?.zonaLienzo?.getBoundingClientRect();
      if (!cajas.length || !rect || !rect.width || !rect.height) {
        this.centrarVista();
        return;
      }
      const minX = Math.min(...cajas.map(c => c.x));
      const minY = Math.min(...cajas.map(c => c.y));
      const maxX = Math.max(...cajas.map(c => c.x + c.w));
      const maxY = Math.max(...cajas.map(c => c.y + c.h));
      const margen = 96;
      this.zoom = Math.max(0.1, Math.min(1.25, Math.min(rect.width / (maxX - minX + margen), rect.height / (maxY - minY + margen))));
      this.panX = (rect.width - (maxX - minX) * this.zoom) / 2 - minX * this.zoom;
      this.panY = (rect.height - (maxY - minY) * this.zoom) / 2 - minY * this.zoom;
    },

    agregarAtributo() {
      const c = this.claseActual();
      if (!c || !this.puedeEditarElemento(c.id)) return;
      this._registrarHistorial();
      c.atributos.push({
        id: 'atr_' + Math.random().toString(36).slice(2, 9),
        nombre: `campo${c.atributos.length + 1}`,
        tipo: 'String',
        visibilidad: '-',
        requerido: false,
        es_clave_primaria: false,
        es_estatico: false,
      });
      this.programarGuardado(`Agregó atributo a ${c.nombre}`, c.id);
    },

    eliminarAtributo(idx) {
      const c = this.claseActual();
      if (!c || !this.puedeEditarElemento(c.id)) return;
      this._registrarHistorial();
      c.atributos.splice(idx, 1);
      this.programarGuardado(`Eliminó atributo de ${c.nombre}`, c.id);
    },

    agregarMetodo() {
      const c = this.claseActual();
      if (!c || !this.puedeEditarElemento(c.id)) return;
      this._registrarHistorial();
      c.metodos.push({
        id: 'met_' + Math.random().toString(36).slice(2, 9),
        nombre: `accion${c.metodos.length + 1}`,
        tipo_retorno: 'Boolean',
        visibilidad: '+',
        es_estatico: false,
        es_abstracto: false,
        parametros: [],
        especificacion: null,
      });
      this.programarGuardado(`Agregó método a ${c.nombre}`, c.id);
    },

    eliminarMetodo(idx) {
      const c = this.claseActual();
      if (!c || !this.puedeEditarElemento(c.id)) return;
      this._registrarHistorial();
      c.metodos.splice(idx, 1);
      this.programarGuardado(`Eliminó método de ${c.nombre}`, c.id);
    },

    _planEliminar(items) {
      const ids = new Set(items.map(x => x.id));
      const clases = new Set(items.filter(x => x.tipo === 'clase').map(x => x.id));
      const eliminarRel = new Set(this.modelo.relaciones.filter(r => ids.has(r.id) ||
        clases.has(r.origen_id) || clases.has(r.destino_id)).map(r => r.id));
      const tocados = new Set([...ids, ...eliminarRel]);
      this.modelo.relaciones.filter(r => clases.has(r.clase_asociativa_id)).forEach(r => tocados.add(r.id));
      this.modelo.notas.filter(n => clases.has(n.conectada_a_id)).forEach(n => tocados.add(n.id));
      return {ids, clases, eliminarRel, tocados};
    },

    async eliminarSeleccion(items = this._seleccionActual()) {
      const seleccion = items.filter(x => this._elemento(x.tipo,x.id));
      if (!this.puedeEditar || !seleccion.length) return;
      const previo = this._planEliminar(seleccion);
      if ([...previo.tocados].some(id => !this.puedeEditarElemento(id))) {
        window.mostrarToast('warning', 'Hay elementos afectados que otro colaborador está editando.');
        return;
      }
      const ok = await window.pedirConfirmacion({
        titulo: seleccion.length === 1 ? '¿Eliminar este elemento UML?' : `¿Eliminar ${seleccion.length} elementos UML?`,
        descripcion: 'Se quitarán los elementos elegidos y los conectores de las clases eliminadas. Puedes deshacer el cambio.',
        etiquetaConfirmar: 'Eliminar', peligroso: true,
      });
      if (!ok || seleccion.some(x => !this._elemento(x.tipo,x.id))) return;
      const plan = this._planEliminar(seleccion);
      if (!this.puedeEditar || [...plan.tocados].some(id => !this.puedeEditarElemento(id)) ||
          !this._igual([...previo.tocados].sort(), [...plan.tocados].sort())) {
        window.mostrarToast('warning', 'El diagrama cambió o está bloqueado. Repite la eliminación.');
        return;
      }
      this._registrarHistorial();
      this.modelo.clases = this.modelo.clases.filter(c => !plan.clases.has(c.id));
      this.modelo.relaciones = this.modelo.relaciones.filter(r => !plan.eliminarRel.has(r.id))
        .map(r => plan.clases.has(r.clase_asociativa_id) ? {...r, clase_asociativa_id: null} : r);
      this.modelo.notas = this.modelo.notas.filter(n => !plan.ids.has(n.id))
        .map(n => plan.clases.has(n.conectada_a_id) ? {...n, conectada_a_id: null} : n);
      this.limpiarSeleccion();
      this.programarGuardado('Eliminó elementos UML');
    },

    eliminarClaseActual() {
      const c = this.claseActual(); return c ? this.eliminarSeleccion([{tipo: 'clase', id: c.id}]) : null;
    },

    eliminarRelacionActual() {
      const r = this.relacionActual(); return r ? this.eliminarSeleccion([{tipo: 'relacion', id: r.id}]) : null;
    },

    eliminarNotaActual() {
      const n = this.notaActual(); return n ? this.eliminarSeleccion([{tipo: 'nota', id: n.id}]) : null;
    },

    // --- Modal de Reglas de Negocio en Método ---
    abrirModalMetodo(clase, metodo) {
      this.claseMetodoEditando = clase;
      this.metodoEditando = metodo;
      const e = metodo.especificacion || {};
      this.formMetodo = {
        descripcion_funcional: e.descripcion_funcional || '',
        tipo_operacion: e.tipo_operacion || 'business_action',
        exposicion: e.exposicion || 'user_action',
        metodo_http: e.metodo_http || 'POST',
        ruta: e.ruta || '',
        precondiciones_txt: (e.precondiciones || []).join('\n'),
        postcondiciones_txt: (e.postcondiciones || []).join('\n'),
      };
      this.modalMetodoAbierto = true;
    },

    guardarModalMetodo() {
      if (!this.metodoEditando || !this.claseMetodoEditando || !this.puedeEditarElemento(this.claseMetodoEditando.id)) return;
      this._registrarHistorial();
      const pre = this.formMetodo.precondiciones_txt.split('\n').map((s) => s.trim()).filter(Boolean);
      const post = this.formMetodo.postcondiciones_txt.split('\n').map((s) => s.trim()).filter(Boolean);
      this.metodoEditando.especificacion = {
        descripcion_funcional: this.formMetodo.descripcion_funcional.trim(),
        tipo_operacion: this.formMetodo.tipo_operacion,
        exposicion: this.formMetodo.exposicion,
        metodo_http: this.formMetodo.metodo_http,
        ruta: this.formMetodo.ruta.trim(),
        precondiciones: pre,
        postcondiciones: post,
        reglas_negocio: (this.metodoEditando.especificacion && this.metodoEditando.especificacion.reglas_negocio) || [],
        estado_preparacion: this.formMetodo.descripcion_funcional.trim() ? 'listo' : 'borrador',
      };
      this.modalMetodoAbierto = false;
      this.programarGuardado(`Actualizó reglas de negocio en ${this.claseMetodoEditando.nombre}.${this.metodoEditando.nombre}`, this.claseMetodoEditando.id);
      window.mostrarToast('success', 'Reglas de negocio guardadas en el método.');
    },

    // --- Arrastre, Puertos (draw.io), Redimensión, Pan y Zoom ---
    _coordsLienzo(e) {
      const rect = this.$refs.zonaLienzo.getBoundingClientRect();
      return {x: (e.clientX - rect.left - this.panX) / this.zoom,
              y: (e.clientY - rect.top - this.panY) / this.zoom};
    },

    _ajustarValor(v, paso = 20) {
      return Math.round(v / (this.ajusteCuadricula ? paso : 1)) * (this.ajusteCuadricula ? paso : 1);
    },

    _posicionNueva(ancho, alto) {
      const rect = this.$refs?.zonaLienzo?.getBoundingClientRect();
      if (!rect) return null;
      const x = (rect.width / 2 - this.panX) / this.zoom - ancho / 2;
      const y = (rect.height / 2 - this.panY) / this.zoom - alto / 2;
      const existentes = [...this.modelo.clases, ...this.modelo.notas];
      for (let i = 0; i < 20; i++) {
        const p = {x: this._ajustarValor(x + i * 40), y: this._ajustarValor(y + i * 40)};
        if (!existentes.some(e => p.x < e.x + (e.ancho || 230) && p.x + ancho > e.x &&
          p.y < e.y + (e.alto || 140) && p.y + alto > e.y)) return p;
      }
      return {x: this._ajustarValor(x), y: this._ajustarValor(y)};
    },

    posicionVisual(item) {
      return this.arrastrando?.posiciones?.[item.id] || {x: item.x, y: item.y};
    },

    anchoVisual(item) {
      return this.redimensionando?.id === item.id ? this.redimensionando.ancho : (item.ancho || 230);
    },

    _iniciarGesto(e) {
      if (this.edicionInline) return false;
      if (this.punteroActivo !== null || (e.button !== 0 && e.button !== 1 && e.button !== 2)) return false;
      if (e.button === 1 || e.button === 2) e.preventDefault?.();
      this.punteroActivo = e.pointerId ?? 1;
      return true;
    },

    _esPuntero(e) {
      return !e || this.punteroActivo === (e.pointerId ?? 1);
    },

    _quierePan(e) {
      return this.herramienta === 'mano' || this.espacioPulsado || e.button === 1 || e.button === 2;
    },

    // --- Edición directa inline sobre la tarjeta UML (estilo StarUML / Enterprise Architect) ---
    _normalizarIdInline(crudo, pascal = false) {
      const sinTildes = String(crudo || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
      const partes = sinTildes.replace(/[^A-Za-z0-9_]+/g, ' ').trim().split(/\s+/).filter(Boolean);
      if (!partes.length) return '';
      const unido = partes.map((w, idx) => (idx === 0 && !pascal ? w[0].toLowerCase() + w.slice(1) : w[0].toUpperCase() + w.slice(1))).join('');
      return /^[0-9]/.test(unido) ? `_${unido}` : unido;
    },

    _normalizarTipoInline(crudo, defecto = 'String') {
      const limpio = String(crudo || '').trim();
      if (!limpio) return defecto;
      const mapa = {
        str: 'String', string: 'String', text: 'Text', char: 'Character',
        int: 'Integer', integer: 'Integer', short: 'Short', long: 'Long',
        double: 'Double', float: 'Float', num: 'Double', number: 'Double',
        dec: 'BigDecimal', decimal: 'BigDecimal', bigdecimal: 'BigDecimal', money: 'BigDecimal',
        bool: 'Boolean', boolean: 'Boolean',
        date: 'LocalDate', localdate: 'LocalDate',
        time: 'LocalTime', localtime: 'LocalTime',
        datetime: 'LocalDateTime', localdatetime: 'LocalDateTime',
        uuid: 'UUID', void: 'void',
      };
      return mapa[limpio.toLowerCase()] || limpio;
    },

    esEditandoInline(tipo, claseId, itemId = null) {
      const ed = this.edicionInline;
      if (!ed || ed.tipo !== tipo || ed.claseId !== claseId) return false;
      return itemId === null ? ed.itemId === null : String(ed.itemId) === String(itemId);
    },

    iniciarEdicionInline(tipo, clase, item = null) {
      if (!clase || !this.puedeEditarElemento(clase.id) || this.herramienta === 'mano' || this.espacioPulsado) return;
      this.seleccionarElemento('clase', clase.id);
      let valor = '';
      let itemId = null;
      if (tipo === 'nombre') {
        valor = clase.nombre || '';
      } else if (tipo === 'atributo' && item) {
        itemId = item.id;
        valor = `${item.visibilidad || '-'} ${item.nombre}: ${item.tipo || 'String'}${item.es_clave_primaria ? ' PK' : ''}`;
      } else if (tipo === 'metodo' && item) {
        itemId = item.id;
        const ps = (item.parametros || []).map((p) => `${p.nombre}: ${p.tipo}`).join(', ');
        valor = `${item.visibilidad || '+'} ${item.nombre}(${ps}): ${item.tipo_retorno || 'void'}`;
      } else if (tipo === 'enum' && item !== null) {
        itemId = item;
        valor = (clase.valores_enum || [])[item] || '';
      }
      this.edicionInline = { tipo, claseId: clase.id, itemId, valor, esNuevo: false };
      this.$nextTick(() => {
        const input = document.querySelector('.uml-inline-input');
        if (input) { input.focus(); input.select(); }
      });
    },

    agregarInlineRapido(tipo, clase) {
      if (!clase || !this.puedeEditarElemento(clase.id)) return;
      this.seleccionarElemento('clase', clase.id);
      const valorDefecto = tipo === 'atributo'
        ? '- nuevoCampo: String'
        : (tipo === 'metodo' ? '+ operar(): void' : 'NUEVO_VALOR');
      this.edicionInline = { tipo, claseId: clase.id, itemId: '__nuevo__', valor: valorDefecto, esNuevo: true };
      this.$nextTick(() => {
        const input = document.querySelector('.uml-inline-input');
        if (input) { input.focus(); input.select(); }
      });
    },

    cancelarEdicionInline() {
      this.edicionInline = null;
    },

    confirmarEdicionInline(continuar = false) {
      const ed = this.edicionInline;
      if (!ed) return;
      const clase = this.modelo.clases.find((c) => c.id === ed.claseId);
      const texto = String(ed.valor || '').trim();
      this.edicionInline = null;
      if (!clase || !this.puedeEditarElemento(clase.id)) return;
      if (!texto) {
        // Si era nuevo y quedó vacío, no agrega nada.
        return;
      }

      if (ed.tipo === 'nombre') {
        const nuevoNombre = this._normalizarIdInline(texto, true);
        if (!nuevoNombre) return;
        if (this.modelo.clases.some((c) => c.id !== clase.id && c.nombre.toLowerCase() === nuevoNombre.toLowerCase())) {
          window.mostrarToast('warning', `Ya existe una clase llamada «${nuevoNombre}».`);
          return;
        }
        if (nuevoNombre !== clase.nombre) {
          this._registrarHistorial();
          clase.nombre = nuevoNombre;
          this.programarGuardado(`Renombró clase a ${nuevoNombre}`, clase.id);
        }
        return;
      }

      if (ed.tipo === 'enum') {
        const limpio = this._normalizarIdInline(texto, true).toUpperCase();
        if (!limpio) return;
        clase.valores_enum ||= [];
        if (ed.esNuevo) {
          if (clase.valores_enum.includes(limpio)) {
            window.mostrarToast('warning', `El valor «${limpio}» ya existe en ${clase.nombre}.`);
            return;
          }
          this._registrarHistorial();
          clase.valores_enum.push(limpio);
          this.programarGuardado(`Agregó valor ${limpio} a ${clase.nombre}`, clase.id);
          if (continuar) this.agregarInlineRapido('enum', clase);
        } else {
          const idx = Number(ed.itemId);
          if (idx >= 0 && idx < clase.valores_enum.length && clase.valores_enum[idx] !== limpio) {
            this._registrarHistorial();
            clase.valores_enum[idx] = limpio;
            this.programarGuardado(`Editó valor enum en ${clase.nombre}`, clase.id);
          }
        }
        return;
      }

      if (ed.tipo === 'atributo') {
        const esPk = /(?:«?pk»?)\s*$/i.test(texto);
        const sinPk = texto.replace(/\s*(?:«?pk»?)\s*$/i, '').trim();
        const m = sinPk.match(/^([+\-#~])?\s*([^:]+?)(?:\s*:\s*(.+))?$/);
        if (!m) return;
        const vis = m[1] || '-';
        const nombre = this._normalizarIdInline(m[2], false);
        const tipo = this._normalizarTipoInline(m[3], 'String');
        if (!nombre) return;
        clase.atributos ||= [];
        if (ed.esNuevo) {
          if (clase.atributos.some((a) => a.nombre.toLowerCase() === nombre.toLowerCase())) {
            window.mostrarToast('warning', `El atributo «${nombre}» ya existe en ${clase.nombre}.`);
            return;
          }
          this._registrarHistorial();
          clase.atributos.push({
            id: 'atr_' + Math.random().toString(36).slice(2, 9),
            nombre, tipo, visibilidad: vis,
            es_clave_primaria: esPk, es_estatico: false, requerido: false,
          });
          this.programarGuardado(`Agregó atributo ${nombre} a ${clase.nombre}`, clase.id);
          if (continuar) this.agregarInlineRapido('atributo', clase);
        } else {
          const atr = clase.atributos.find((a) => a.id === ed.itemId);
          if (!atr) return;
          if (clase.atributos.some((a) => a.id !== atr.id && a.nombre.toLowerCase() === nombre.toLowerCase())) {
            window.mostrarToast('warning', `El atributo «${nombre}» ya existe en ${clase.nombre}.`);
            return;
          }
          if (atr.nombre !== nombre || atr.tipo !== tipo || atr.visibilidad !== vis || Boolean(atr.es_clave_primaria) !== esPk) {
            this._registrarHistorial();
            atr.visibilidad = vis;
            atr.nombre = nombre;
            atr.tipo = tipo;
            atr.es_clave_primaria = esPk;
            this.programarGuardado(`Editó atributo ${nombre} en ${clase.nombre}`, clase.id);
          }
        }
        return;
      }

      if (ed.tipo === 'metodo') {
        const m = texto.match(/^([+\-#~])?\s*([^(:\s]+)\s*(?:\(([^)]*)\))?(?:\s*:\s*(.+))?$/);
        if (!m) return;
        const vis = m[1] || '+';
        const nombre = this._normalizarIdInline(m[2], false);
        if (!nombre) return;
        const retorno = this._normalizarTipoInline(m[4], 'void');
        const parametros = (m[3] || '').split(',').map((s) => s.trim()).filter(Boolean).map((seg, idx) => {
          const partes = seg.split(':').map((x) => x.trim());
          return {
            nombre: this._normalizarIdInline(partes[0] || `param${idx + 1}`, false) || `param${idx + 1}`,
            tipo: this._normalizarTipoInline(partes[1], 'String'),
            requerido: true,
          };
        });
        clase.metodos ||= [];
        if (ed.esNuevo) {
          this._registrarHistorial();
          clase.metodos.push({
            id: 'met_' + Math.random().toString(36).slice(2, 9),
            nombre, tipo_retorno: retorno, visibilidad: vis,
            es_estatico: false, es_abstracto: false, parametros, especificacion: null,
          });
          this.programarGuardado(`Agregó método ${nombre}() a ${clase.nombre}`, clase.id);
          if (continuar) this.agregarInlineRapido('metodo', clase);
        } else {
          const met = clase.metodos.find((x) => x.id === ed.itemId);
          if (!met) return;
          this._registrarHistorial();
          met.visibilidad = vis;
          met.nombre = nombre;
          met.tipo_retorno = retorno;
          met.parametros = parametros;
          this.programarGuardado(`Editó método ${nombre}() en ${clase.nombre}`, clase.id);
        }
      }
    },

    iniciarConexionPuerto(e, clase, puerto) {
      if (this._quierePan(e)) return this.iniciarPan(e, true);
      if (!this.puedeEditar || !this._iniciarGesto(e)) return;
      const tipo = this.herramienta.startsWith('rel:') ? this.herramienta.slice(4) : 'asociacion';
      const x1 = (clase.x || 0) + puerto.x;
      const y1 = (clase.y || 0) + puerto.y;
      this.conexionBorrador = {origenId: clase.id, tipo, x1, y1, x2: x1, y2: y1, inicioX: e.clientX, inicioY: e.clientY, movio: false};
    },

    cambiarExtremoRelacion(extremo, evento) {
      const r = this.relacionActual();
      if (!r || !['origen_id','destino_id'].includes(extremo)) return;
      this._confirmarReconexion({reconectarId:r.id, extremo, relacionBase:this._copiar(r)}, evento.target.value);
      evento.target.value = r[extremo];
    },

    iniciarReconexion(e, r, extremo) {
      if (this._quierePan(e)) return this.iniciarPan(e, true);
      if (!this.puedeEditarElemento(r.id) || !['origen_id','destino_id'].includes(extremo) || !this._iniciarGesto(e)) return;
      const g = this.geomRel(r);
      const invertir = extremo === 'origen_id';
      this.conexionBorrador = {
        reconectarId: r.id, extremo, relacionBase: this._copiar(r),
        x1: invertir ? g.x2 : g.x1, y1: invertir ? g.y2 : g.y1,
        x2: invertir ? g.x1 : g.x2, y2: invertir ? g.y1 : g.y2,
        inicioX: e.clientX, inicioY: e.clientY, movio: false,
      };
    },

    _confirmarReconexion(b, destino) {
      const r = this._elemento('relacion', b.reconectarId);
      if (!r || !this._igual(r, b.relacionBase) || !this.puedeEditarElemento(r.id) || !this._elemento('clase', destino)) return;
      if (r[b.extremo] === destino) return;
      const nuevo = {...r, [b.extremo]: destino};
      if (nuevo.origen_id === nuevo.destino_id && ['herencia','realizacion'].includes(nuevo.tipo)) {
        window.mostrarToast('warning', 'Ese tipo de relación no permite que una clase sea su propio destino.');
        return;
      }
      if (nuevo.clase_asociativa_id && [nuevo.origen_id,nuevo.destino_id].includes(nuevo.clase_asociativa_id)) {
        window.mostrarToast('warning', 'La clase asociativa debe ser diferente de los extremos.');
        return;
      }
      // Identidad semántica equivalente a clave_relacion() del dominio.
      const firma = v => {
        if (['herencia','realizacion','dependencia'].includes(v.tipo))
          return JSON.stringify([v.tipo,v.origen_id,v.destino_id]);
        const extremos = [[v.origen_id,(v.rol_origen || '').trim().toLowerCase()],
          [v.destino_id,(v.rol_destino || '').trim().toLowerCase()]];
        if (v.tipo === 'asociacion') extremos.sort((a,b) =>
          a[0].localeCompare(b[0]) || a[1].localeCompare(b[1]));
        return JSON.stringify([v.tipo,extremos,v.clase_asociativa_id || null]);
      };
      if (firma(nuevo) !== firma(r) && this.modelo.relaciones.some(v => v.id !== r.id && firma(v) === firma(nuevo))) {
        window.mostrarToast('warning', 'Ya existe esa relación.');
        return;
      }
      this._registrarHistorial();
      r[b.extremo] = destino;
      this.programarGuardado('Reconectó relación UML', r.id);
    },

    iniciarRedimensionClase(e, clase) {
      if (this._quierePan(e)) return this.iniciarPan(e, true);
      if (!this.puedeEditarElemento(clase.id) || !this._iniciarGesto(e)) return;
      this.redimensionando = {id: clase.id, startX: e.clientX, origAncho: clase.ancho || 230, ancho: clase.ancho || 230};
    },

    _iniciarArrastre(e, tipo, item) {
      if (this._quierePan(e)) return this.iniciarPan(e, true);
      if (this.herramienta.startsWith('rel:') || e.button !== 0) return;
      if (e.shiftKey || e.ctrlKey || e.metaKey) {
        this.alternarSeleccion(tipo, item.id);
        return;
      }
      if (!this.estaSeleccionado(item.id)) this.seleccionarElemento(tipo, item.id);
      const seleccion = this._seleccionActual();
      if (!seleccion.length || seleccion.some(x => !['clase','nota'].includes(x.tipo) || !this._elemento(x.tipo,x.id) || !this.puedeEditarElemento(x.id))) return;
      if (!this._iniciarGesto(e)) return;
      const base = seleccion.map(x => {
        const elem = this._elemento(x.tipo, x.id);
        return {...x, x: elem.x, y: elem.y};
      });
      this.arrastrando = {startX: e.clientX, startY: e.clientY, base, ancla: item.id, posiciones: {}, movio: false};
    },

    _emitirCursor(e, forzar = false) {
      if (!this.wsConectado || !this.$refs?.zonaLienzo) return;
      const ahora = Date.now();
      if (!forzar && ahora - this._timerCursor < 65) return;
      const rect = this.$refs.zonaLienzo.getBoundingClientRect();
      const dentro =
        this.$refs.zonaLienzo.contains(e.target) ||
        (e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom);
      if (!dentro) return;
      this._timerCursor = ahora;
      const p = this._coordsLienzo(e);
      if (Number.isFinite(p.x) && Number.isFinite(p.y)) {
        this.enviarWs({ tipo: 'CURSOR', x: Math.round(p.x), y: Math.round(p.y) });
      }
    },

    iniciarArrastreClase(e, c) {
      this._emitirCursor(e, true);
      this._iniciarArrastre(e, 'clase', c);
    },

    iniciarArrastreNota(e, n) {
      this._emitirCursor(e, true);
      this._iniciarArrastre(e, 'nota', n);
    },

    iniciarPan(e, forzar = false) {
      this._emitirCursor(e, true);
      if (!forzar && e.target !== this.$refs.svgLienzo) return;
      if (!forzar && !this._quierePan(e) && this.herramienta.startsWith('rel:') && e.pointerType !== 'touch') return;
      if (!this._iniciarGesto(e)) return;
      if (forzar || this._quierePan(e) || e.pointerType === 'touch') {
        this.panInicio = {startX: e.clientX, startY: e.clientY, origX: this.panX, origY: this.panY};
      } else {
        const p = this._coordsLienzo(e);
        this.marcoSeleccion = {x1: p.x, y1: p.y, x2: p.x, y2: p.y, inicioX: e.clientX, inicioY: e.clientY,
          acumular: e.shiftKey || e.ctrlKey || e.metaKey, movio: false};
      }
    },

    moverPuntero(e) {
      this._emitirCursor(e);
      if (this.punteroActivo !== null && !this._esPuntero(e)) return;
      if (this.conexionBorrador) {
        const p = this._coordsLienzo(e);
        const b = this.conexionBorrador;
        b.x2 = p.x; b.y2 = p.y;
        b.movio ||= Math.hypot(e.clientX - b.inicioX, e.clientY - b.inicioY) >= 4;
        return;
      }
      if (this.redimensionando) {
        const r = this.redimensionando;
        const dx = (e.clientX - r.startX) / this.zoom;
        r.ancho = Math.abs(e.clientX - r.startX) < 4 ? r.origAncho :
          Math.max(210, Math.min(1000, this._ajustarValor(r.origAncho + dx, 10)));
        return;
      }
      if (this.arrastrando) {
        const a = this.arrastrando;
        const dx = (e.clientX - a.startX) / this.zoom;
        const dy = (e.clientY - a.startY) / this.zoom;
        if (Math.hypot(e.clientX - a.startX, e.clientY - a.startY) < 4 && !a.movio) return;
        a.movio = true;
        const ancla = a.base.find(x => x.id === a.ancla) || a.base[0];
        // Un delta común conserva la distancia entre los elementos del grupo.
        const mx = this._ajustarValor(ancla.x + dx) - ancla.x;
        const my = this._ajustarValor(ancla.y + dy) - ancla.y;
        a.posiciones = Object.fromEntries(a.base.map(x => [x.id, {x: x.x + mx, y: x.y + my}]));
        return;
      }
      if (this.panInicio) {
        this.panX = this.panInicio.origX + e.clientX - this.panInicio.startX;
        this.panY = this.panInicio.origY + e.clientY - this.panInicio.startY;
        return;
      }
      if (this.marcoSeleccion) {
        const p = this._coordsLienzo(e);
        const m = this.marcoSeleccion;
        m.x2 = p.x; m.y2 = p.y;
        m.movio ||= Math.hypot(e.clientX - m.inicioX, e.clientY - m.inicioY) >= 4;
        return;
      }
    },

    _marcoRect() {
      const m = this.marcoSeleccion;
      return m ? {x: Math.min(m.x1, m.x2), y: Math.min(m.y1, m.y2),
        w: Math.abs(m.x2 - m.x1), h: Math.abs(m.y2 - m.y1)} : {x: 0, y: 0, w: 0, h: 0};
    },

    _finalizarMarco() {
      const m = this.marcoSeleccion;
      if (!m.movio) {
        if (!m.acumular) this.limpiarSeleccion();
        return;
      }
      const r = this._marcoRect();
      const dentro = (x, y, w, h) => x >= r.x && y >= r.y && x + w <= r.x + r.w && y + h <= r.y + r.h;
      const items = [
        ...this.modelo.clases.filter(c => dentro(c.x, c.y, c.ancho || 230, this.altoClase(c))).map(c => ({tipo: 'clase', id: c.id})),
        ...this.modelo.notas.filter(n => dentro(n.x, n.y, n.ancho || 210, n.alto || 90)).map(n => ({tipo: 'nota', id: n.id})),
      ];
      this._fijarSeleccion(m.acumular ? [...this._seleccionActual(), ...items] : items);
    },

    _confirmarMovimiento() {
      const a = this.arrastrando;
      const elementos = a.base.map(x => ({base: x, actual: this._elemento(x.tipo, x.id), pos: a.posiciones[x.id]}));
      if (!a.movio || !elementos.some(x => x.pos && (x.pos.x !== x.base.x || x.pos.y !== x.base.y))) return;
      if (elementos.some(x => !x.actual || !this.puedeEditarElemento(x.base.id) ||
        x.actual.x !== x.base.x || x.actual.y !== x.base.y)) {
        window.mostrarToast('warning', 'El grupo cambió o está bloqueado. Repite el movimiento.');
        return;
      }
      this._registrarHistorial();
      elementos.forEach(x => Object.assign(x.actual, x.pos));
      this.programarGuardado(elementos.length > 1 ? 'Movió selección UML' : 'Movió elemento UML');
    },

    soltarPuntero(e = null) {
      if (this.punteroActivo === null || !this._esPuntero(e)) return;
      if (e) this.moverPuntero(e);
      if (this.conexionBorrador) {
        const b = this.conexionBorrador;
        const bajoPuntero = e && typeof document.elementFromPoint === 'function' ?
          document.elementFromPoint(e.clientX, e.clientY) : e?.target;
        const destino = bajoPuntero?.closest?.('[data-clase-id]')?.getAttribute('data-clase-id');
        if (b.movio && destino) {
          if (b.reconectarId) this._confirmarReconexion(b, destino);
          else this._crearRelacionEntre(b.origenId, destino, b.tipo);
        }
      } else if (this.redimensionando) {
        const r = this.redimensionando;
        const c = this._elemento('clase', r.id);
        if (c && r.ancho !== r.origAncho && (c.ancho || 230) === r.origAncho && this.puedeEditarElemento(r.id)) {
          this._registrarHistorial();
          c.ancho = r.ancho;
          this.programarGuardado('Redimensionó clase', c.id);
        }
      } else if (this.arrastrando) this._confirmarMovimiento();
      else if (this.marcoSeleccion) this._finalizarMarco();
      this.cancelarGesto();
    },

    cancelarGesto() {
      this.punteroActivo = null;
      this.arrastrando = null;
      this.redimensionando = null;
      this.conexionBorrador = null;
      this.marcoSeleccion = null;
      this.panInicio = null;
    },

    cambiarZoom(delta, punto = null) {
      const anterior = this.zoom;
      const z = Math.max(0.1, Math.min(3, +(anterior + delta).toFixed(3)));
      if (z === anterior) return;
      const rect = this.$refs?.zonaLienzo?.getBoundingClientRect();
      const p = punto || {x: (rect?.width || 0) / 2, y: (rect?.height || 0) / 2};
      this.panX = p.x - (p.x - this.panX) * z / anterior;
      this.panY = p.y - (p.y - this.panY) * z / anterior;
      this.zoom = z;
    },

    hacerZoomRueda(e) {
      const rect = this.$refs.zonaLienzo.getBoundingClientRect();
      this.cambiarZoom(this.zoom * (e.deltaY < 0 ? 0.12 : -0.12), {x: e.clientX - rect.left, y: e.clientY - rect.top});
    },

    moverSeleccion(dx, dy) {
      const items = this._seleccionActual().filter(x => ['clase','nota'].includes(x.tipo));
      const elementos = items.map(x => this._elemento(x.tipo, x.id));
      if (!items.length || items.some((x, i) => !elementos[i] || !this.puedeEditarElemento(x.id))) return;
      this._registrarHistorial();
      elementos.forEach(e => {e.x += dx; e.y += dy;});
      this.programarGuardado('Movió selección con teclado');
    },

    alinearSeleccion(eje) {
      const items = this._seleccionActual();
      const elementos = items.map(x => this._elemento(x.tipo, x.id));
      if (!['x','y'].includes(eje) || items.length < 2 || items.some((x,i) => !elementos[i] ||
        !['clase','nota'].includes(x.tipo) || !this.puedeEditarElemento(x.id))) return;
      const valor = Math.min(...elementos.map(x => x[eje]));
      if (elementos.every(x => x[eje] === valor)) return;
      this._registrarHistorial();
      elementos.forEach(x => {x[eje] = valor;});
      this.programarGuardado('Alineó selección UML');
    },

    teclaLienzo(e) {
      const tag = e.target?.tagName || '';
      const escribiendo = ['INPUT','TEXTAREA','SELECT'].includes(tag) || e.target?.isContentEditable;
      if (e.defaultPrevented || escribiendo || e.target?.closest?.('.modal-caja')) return;
      if (e.key === 'Escape') {
        const gesto = this.punteroActivo !== null || this.origenRelacionId;
        this.cancelarGesto();
        this.origenRelacionId = null;
        this.herramienta = 'seleccionar';
        if (!gesto) this.limpiarSeleccion();
        return;
      }
      if (e.code === 'Space' && tag !== 'BUTTON' && tag !== 'A') {
        e.preventDefault(); this.espacioPulsado = true; return;
      }
      if (!e.ctrlKey && !e.metaKey && !e.altKey && tag !== 'BUTTON' && tag !== 'A') {
        const kl = e.key.toLowerCase();
        if (kl === 'v') { this.seleccionarHerramienta('seleccionar'); return; }
        if (kl === 'h') { this.seleccionarHerramienta('mano'); return; }
      }
      if (e.ctrlKey || e.metaKey) {
        const k = e.key.toLowerCase();
        if (k === 'a') { e.preventDefault(); this.seleccionarTodo(); return; }
        if (!this.puedeEditar) return;
        if (k === 'z') { e.preventDefault(); e.shiftKey ? this.rehacer() : this.deshacer(); return; }
        if (k === 'y') { e.preventDefault(); this.rehacer(); return; }
        if (k === 'd' && this.tipoSeleccion === 'clase') { e.preventDefault(); this.duplicarClaseActual(); return; }
      }
      if (!this.puedeEditar || this.punteroActivo !== null) return;
      const paso = e.shiftKey ? 20 : 1;
      const dirs = {ArrowLeft: [-paso, 0], ArrowRight: [paso, 0], ArrowUp: [0, -paso], ArrowDown: [0, paso]};
      if (dirs[e.key] && this._seleccionActual().length && tag !== 'BUTTON' && tag !== 'A') {
        e.preventDefault(); this.moverSeleccion(...dirs[e.key]);
      } else if (e.key === 'Delete' && this._seleccionActual().length && !['BUTTON','A'].includes(tag)) {
        e.preventDefault();
        if (this.tipoSeleccion === 'grupo') this.eliminarSeleccion();
        else if (this.tipoSeleccion === 'relacion') this.eliminarRelacionActual();
        else if (this.tipoSeleccion === 'nota') this.eliminarNotaActual();
        else if (this.tipoSeleccion === 'clase') this.eliminarClaseActual();
      }
    },

    centrarVista() {
      this.zoom = 1;
      this.panX = 24;
      this.panY = 24;
    },

    // --- Guardado y Validación QA ---
    guardarCambio(resumen) {
      this.programarGuardado(resumen, this.seleccionadoId);
    },

    programarGuardado(resumen, elementoId = null) {
      if (!this.puedeEditar) return;
      this.cambiosSinGuardar = true;
      if (this.conflictosEdicion.length) return;
      this.estadoGuardado = 'Guardando…';
      clearTimeout(this._timerGuardado);
      this._timerGuardado = setTimeout(() => this.persistirLienzo(resumen, elementoId), 350);
    },

    _deltaModelo(base, actual) {
      const cambios = {};
      for (const grupo of ['clases', 'relaciones', 'notas']) {
        const b = new Map((base[grupo] || []).map(e => [e.id, e]));
        const a = new Map((actual[grupo] || []).map(e => [e.id, e]));
        const eliminar = [...b.keys()].filter(id => !a.has(id));
        const guardar = [...a.values()].filter(e => !this._igual(e, b.get(e.id)));
        if (eliminar.length || guardar.length) cambios[grupo] = { eliminar, guardar };
      }
      if (!this._igual(base.metadatos, actual.metadatos)) cambios.metadatos = actual.metadatos;
      return cambios;
    },

    async aplicarOperacionGranular(operacion, elementoId, datos) {
      // Las mutaciones locales se agrupan por ID; también los movimientos.
      this.programarGuardado(operacion, elementoId);
    },

    async persistirLienzo(resumen, elementoId = null, reintentos = 0) {
      if (!this.puedeEditar || this.conflictosEdicion.length || this.guardandoEnCurso) return;
      const enviado = this._copiar(this.modelo);
      const cambios = this._deltaModelo(this.modeloBase || enviado, enviado);
      if (!Object.keys(cambios).length) {
        this.cambiosSinGuardar = false;
        this.estadoGuardado = 'Sincronizado';
        return;
      }
      this.guardandoEnCurso = true;
      let reintentar = false;
      try {
        const res = await fetch(this.rutasApi.urlModelo, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': this.csrf() },
          body: JSON.stringify({
            operacion: 'aplicar_lote',
            datos: { cambios },
            revision_esperada: this.revision,
          }),
        });
        const data = await res.json();
        if (res.status === 409 && data.modelo_actual) {
          this.fusionarModeloRemoto(data.modelo_actual, data.revision_actual);
          clearTimeout(this._timerGuardado);
          reintentar = !this.conflictosEdicion.length && reintentos < 2 && this.cambiosSinGuardar;
          if (!reintentar && !this.conflictosEdicion.length) this.estadoGuardado = 'Cambios pendientes: vuelve a guardar';
          return;
        }
        if (!res.ok) {
          this.estadoGuardado = 'Cambios pendientes';
          window.mostrarToast(res.status === 423 ? 'warning' : 'error', data.mensaje || 'No se pudo guardar.');
          return;
        }
        if (data.revision >= this.revision) {
          const confirmado = data.modelo || enviado;
          this.modeloBase = this._copiar(confirmado);
          this.modelo = this._fusionarConfirmacion(enviado, this.modelo, confirmado);
          if (this._seleccionActual().some(x => !this._elemento(x.tipo, x.id))) this._fijarSeleccion(this._seleccionActual());
          this.revision = data.revision;
          // El ACK normalizado no se trata como conflicto remoto.
          this.validacion = data.validacion;
        }
        this.cambiosSinGuardar = !this._igual(this.modelo, this.modeloBase);
        if (this.conflictosEdicion.length) this.estadoGuardado = 'Conflicto: elige qué conservar';
        else if (this.cambiosSinGuardar) reintentar = true;
        else this.estadoGuardado = 'Guardado (rev. ' + this.revision + ')';
      } catch (_) {
        this.estadoGuardado = 'Sin conexión: cambios pendientes';
      } finally {
        this.guardandoEnCurso = false;
        const pendientes = this.eventosPendientesWs.splice(0).sort((a,b) => a.revision-b.revision);
        for (const evento of pendientes) this.procesarEventoWs(evento);
        if (reintentar && !this.conflictosEdicion.length) {
          clearTimeout(this._timerGuardado);
          this._timerGuardado = setTimeout(() => this.persistirLienzo(resumen, elementoId, reintentos + 1), 350);
        }
      }
    },


    async asegurarModeloGuardado() {
      // No consultar/exportar una revisión anterior mientras un PATCH sigue en curso.
      const limite = Date.now() + 10000;
      while (this.guardandoEnCurso && Date.now() < limite) {
        await new Promise(resolve => setTimeout(resolve, 50));
      }
      if (this.cambiosSinGuardar && !this.guardandoEnCurso && !this.conflictosEdicion.length) {
        if (this._timerGuardado) clearTimeout(this._timerGuardado);
        await this.persistirLienzo('Guardado previo a herramienta');
      }
      if (this.cambiosSinGuardar || this.guardandoEnCurso || this.conflictosEdicion.length) {
        throw new Error('Guarda los cambios pendientes y resuelve los conflictos antes de continuar.');
      }
    },

    async navegarConGuardado(evento) {
      if (!this.cambiosSinGuardar && !this.guardandoEnCurso && !this.conflictosEdicion.length) return;
      const destino = evento.currentTarget.href;
      evento.preventDefault();
      try {
        await this.asegurarModeloGuardado();
        window.location.assign(destino);
      } catch (error) {
        window.mostrarToast('warning', error.message);
      }
    },

    async ejecutarValidacion() {
      if (this.qaValidando) return;
      this.qaValidando = true;
      this.qaError = '';
      try {
        await this.asegurarModeloGuardado();
        const res = await fetch(this.rutasApi.urlValidar, {
          method: 'POST',
          headers: { 'X-CSRFToken': this.csrf() },
        });
        if (!res.ok) throw new Error(`No se pudo validar el modelo (${res.status}).`);
        this.validacion = await res.json();
        window.mostrarToast('info', `Validación QA: ${this.validacion.puntaje}/100`);
      } catch (error) {
        this.qaError = error.message || 'No se pudo validar el modelo.';
        window.mostrarToast('error', this.qaError);
      } finally {
        this.qaValidando = false;
      }
    },

    // --- Exportar PNG y Preview XMI ---
    async exportarPng() {
      let url;
      try {
        await this.asegurarModeloGuardado();
        const res = await fetch(this.rutasApi.urlSvg, {cache: 'no-store'});
        if (!res.ok || !res.headers.get('content-type')?.includes('image/svg+xml')) {
          throw new Error(`No se pudo recuperar el SVG (${res.status}).`);
        }
        const svgText = await res.text();
        const blob = new Blob([svgText], { type: 'image/svg+xml;charset=utf-8' });
        url = URL.createObjectURL(blob);
        const img = new Image();
        await new Promise((resolve, reject) => {
          img.onload = resolve;
          img.onerror = () => reject(new Error('El SVG recibido no se puede convertir en imagen.'));
          img.src = url;
        });
        const ancho = img.naturalWidth || img.width;
        const alto = img.naturalHeight || img.height;
        if (!ancho || !alto) throw new Error('El diagrama no tiene dimensiones exportables.');
        const escala = Math.min(2, 8192 / ancho, 8192 / alto, Math.sqrt(16000000 / (ancho * alto)));
        const canvas = document.createElement('canvas');
        canvas.width = Math.max(1, Math.round(ancho * escala));
        canvas.height = Math.max(1, Math.round(alto * escala));
        const ctx = canvas.getContext('2d');
        if (!ctx) throw new Error('El navegador no admite la conversión PNG.');
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const png = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
        if (!png) throw new Error('No se pudo codificar la imagen PNG.');
        const descarga = URL.createObjectURL(png);
        const link = document.createElement('a');
        link.download = `${this.diagramaSlug}.png`;
        link.href = descarga;
        document.body.appendChild(link);
        try { link.click(); } finally {
          link.remove();
          setTimeout(() => URL.revokeObjectURL(descarga), 1000);
        }
        window.mostrarToast('success', 'Imagen PNG preparada para descargar.');
      } catch (error) {
        window.mostrarToast('error', error.message || 'No se pudo exportar la imagen PNG.');
      } finally {
        if (url) URL.revokeObjectURL(url);
      }
    },

    async abrirPreviewXmi(formato = '1.1') {
      const claveTab = formato === '2.1' ? 'xmi21' : 'xmi11';
      this.modalXmiAbierto = true;
      this.previewXmiCache = {};
      await this.cambiarTabXmi(claveTab);
    },

    async cambiarTabXmi(claveTab) {
      this.tabXmi = claveTab;
      if (claveTab === 'json') return;
      const formato = claveTab === 'xmi21' ? '2.1' : '1.1';
      if (this.previewXmiCache[formato]) {
        this.previewXmi = this.previewXmiCache[formato];
        this.xmiListo = true;
        return;
      }
      this.xmiListo = false;
      this.previewXmi = `Generando XMI ${formato} compatible con Enterprise Architect…`;
      try {
        await this.asegurarModeloGuardado();
        const baseUrl = this.rutasApi.urlXmiPreview;
        const urlPreview = formato === '2.1' ? `${baseUrl}${baseUrl.includes('?') ? '&' : '?'}formato=2.1` : baseUrl;
        const res = await fetch(urlPreview, {
          cache: 'no-store',
          headers: {'Accept': 'application/json'},
        });
        if (!res.headers.get('content-type')?.includes('application/json')) throw new Error(`Respuesta no válida (${res.status})`);
        const data = await res.json();
        if (!res.ok || !data.xmi) throw new Error(data.mensaje || `No se pudo exportar (${res.status}).`);
        this.previewXmiCache[formato] = data.xmi;
        if (this.tabXmi === claveTab) {
          this.previewXmi = data.xmi;
          this.xmiListo = true;
        }
      } catch (error) {
        if (this.tabXmi === claveTab) {
          this.previewXmi = error?.message || 'No se pudo generar la vista previa XMI.';
        }
      }
    },

    contenidoPreviewXmi() {
      return this.tabXmi === 'json' ? JSON.stringify(this.modelo, null, 2) : this.previewXmi;
    },

    urlDescargaXmiActiva() {
      const base = this.rutasApi.urlXmiDescargar || '#';
      if (this.tabXmi !== 'xmi21') return base;
      const sep = base.includes('?') ? '&' : '?';
      return `${base}${sep}formato=2.1`;
    },

    async copiarPreviewXmi() {
      if (this.tabXmi !== 'json' && !this.xmiListo) return;
      await navigator.clipboard.writeText(this.contenidoPreviewXmi());
      window.mostrarToast('success', 'Copiado al portapapeles.');
    },

  }));
});
