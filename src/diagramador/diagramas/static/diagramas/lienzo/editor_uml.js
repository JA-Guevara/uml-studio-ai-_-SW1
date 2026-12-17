// =====================================================================
// DIAGRAMADOR UML 2.5 · editor_uml.js
// Lienzo SVG interactivo, Undo/Redo, WebSocket + Bloqueos, IA y Reglas
// =====================================================================

document.addEventListener('alpine:init', () => {
  Alpine.data('editorUML', () => ({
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
    tabXmi: 'xmi',
    previewXmi: 'Cargando XMI…',

    // Asistente IA Dual (Personal 1-a-1 + Chat Grupal estilo WhatsApp con @IA) y Tour
    proveedorIa: 'gemini',
    canalChat: 'grupal',
    mensajesIa: [],
    _cacheMensajesIa: { grupal: [], privado: [] },
    _peticionesHistorialIa: { grupal: 0, privado: 0 },
    participantesChat: [
      { id: 'ia', nombre: 'IA · Asistente UML', etiqueta: 'IA', rol: 'asistente', es_ia: true },
    ],
    noLeidosEquipo: 0,
    mencionActiva: false,
    mencionFiltro: '',
    mencionIndice: 0,
    entradaIa: '',
    iaPensando: false,
    iaConsultando: false,
    iaSolicitud: null,
    iaBorrador: '',
    iaEstado: '',
    iaCancelando: false,
    iaPuedeCancelar: false,
    escuchandoVoz: false,
    fotoIaOriginal: null,
    fotoIaArchivo: null,
    fotoIaPreview: '',
    fotoIaGiro: 0,
    fotoIaManuscrito: false,
    fotoIaPreparando: false,
    reconocimientoVoz: null,
    wsIa: null,
    wsIaConectado: false,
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

    explicarConIa(pregunta) {
      this.pestanaDerecha = 'ia';
      this.canalChat = 'privado';
      this.cargarHistorialIa('privado');
      this.entradaIa = pregunta;
      this.enviarMensajeIa(true);
    },

    conectarWebSocketIa() {
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const url = `${proto}//${window.location.host}/ws/asistente-ia/${this.diagramaId}/`;
      try {
        this.wsIa = new WebSocket(url);
      } catch (_) {
        return;
      }
      this.wsIa.onopen = () => {
        this.wsIaConectado = true;
        this.cargarHistorialIa('privado');
        this.cargarHistorialIa('grupal');
      };
      this.wsIa.onclose = (evento) => {
        this.wsIaConectado = false;
        if (this.iaSolicitud) {
          this._limpiarConsultaIa();
          this.cargarHistorialIa();
          window.mostrarToast('error', 'Conexión de IA interrumpida. Revisa el historial antes de reintentar.');
        }
        if (![4401, 4403].includes(evento.code)) setTimeout(() => this.conectarWebSocketIa(), 2500);
      };
      this.wsIa.onmessage = (evento) => {
        try { this.procesarEventoIa(JSON.parse(evento.data)).catch(() => {}); } catch (_) {}
      };
    },

    _limpiarConsultaIa() {
      this.iaSolicitud = null;
      this.iaBorrador = '';
      this.iaEstado = '';
      this.iaCancelando = false;
      this.iaPuedeCancelar = false;
      this.iaPensando = false;
      this.iaConsultando = false;
    },

    async procesarEventoIa(data) {
      if (!data || typeof data !== 'object') return;
      if (data.evento === 'final' || (!data.evento && data.mensaje_ia_id)) {
        const canalEvento = data.canal || 'grupal';
        const consultaPropia = this.iaSolicitud && data.stream_id === this.iaSolicitud;
        if (consultaPropia) {
          this.iaEstado = 'Recuperando la respuesta guardada.';
          this.iaBorrador = data.respuesta || this.iaBorrador;
          this.iaPuedeCancelar = false;
        }
        if (canalEvento === 'grupal' && (this.pestanaDerecha !== 'ia' || this.canalChat !== 'grupal')) {
          this.noLeidosEquipo += 1;
        }
        if (consultaPropia || canalEvento === this.canalChat) {
          const recuperado = await this.cargarHistorialIa(canalEvento);
          if (consultaPropia && this.iaSolicitud === data.stream_id) {
            this._limpiarConsultaIa();
            if (recuperado === false) window.mostrarToast('error', 'La respuesta se guardó, pero no se pudo actualizar el historial. Reabre el chat.');
          }
        }
        return;
      }
      // Los integrantes reciben el resultado confirmado, pero nunca el borrador de otro usuario.
      if (!this.iaSolicitud || data.stream_id !== this.iaSolicitud) return;
      if (this.iaCancelando && ['preparando', 'reinicio', 'fragmento', 'validando'].includes(data.evento)) return;
      switch (data.evento) {
        case 'preparando':
          this.iaEstado = 'Preparando el contexto…';
          break;
        case 'reinicio':
          this.iaBorrador = '';
          this.iaEstado = `Consultando ${data.motor || 'asistente'}…`;
          break;
        case 'fragmento':
          this.iaBorrador = typeof data.texto === 'string' ? data.texto : '';
          this.iaEstado = 'Recibiendo respuesta…';
          break;
        case 'validando':
          this.iaEstado = 'Validando respuesta y acciones…';
          break;
        case 'guardando':
          this.iaBorrador = typeof data.texto === 'string' ? data.texto : '';
          this.iaEstado = 'Guardando el resultado…';
          this.iaPuedeCancelar = false;
          break;
        case 'cancelando':
          this.iaCancelando = true;
          this.iaEstado = 'Cancelando consulta…';
          break;
        case 'cancelado':
          this._limpiarConsultaIa();
          break;
        case 'error':
          this._limpiarConsultaIa();
          this.cargarHistorialIa();
          window.mostrarToast('error', data.error || 'No se pudo completar la consulta.');
          break;
      }
    },

    cancelarConsultaIa() {
      if (!this.iaSolicitud || !this.iaPuedeCancelar || this.iaCancelando || !this.wsIaConectado) return;
      try {
        this.wsIa.send(JSON.stringify({tipo: 'cancelar', stream_id: this.iaSolicitud}));
        this.iaCancelando = true;
        this.iaEstado = 'Cancelando consulta…';
      } catch (_) {
        window.mostrarToast('error', 'No se pudo enviar la cancelación.');
      }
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
      } else if (ev.tipo === 'ELEMENTO_BLOQUEADO') {
        this.bloqueos = { ...this.bloqueos, [ev.elemento_id]: ev.bloqueado_por };
      } else if (ev.tipo === 'ELEMENTO_DESBLOQUEADO') {
        const copia = { ...this.bloqueos };
        delete copia[ev.elemento_id];
        this.bloqueos = copia;
      } else if (ev.tipo === 'BLOQUEO_RECHAZADO') {
        window.mostrarToast('warning', `${ev.bloqueado_por?.nombre || 'Otro colaborador'} está editando este elemento.`);
      } else if (ev.tipo === 'CURSOR' && ev.usuario_id !== this.usuarioActual.id) {
        this.cursoresRemotos = {
          ...this.cursoresRemotos,
          [ev.usuario_id]: { usuario_id: ev.usuario_id, nombre: ev.nombre, x: ev.x, y: ev.y },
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


    bloqueoDeOtro(elementoId) {
      const b = this.bloqueos[elementoId];
      if (!b || b.usuario_id === this.usuarioActual.id) return null;
      return b;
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
      if (typeof document !== 'undefined' && typeof document.querySelector === 'function' && c && c.id) {
        const nodo = document.querySelector(`.uml-nodo[data-clase-id="${c.id}"]`);
        if (nodo && nodo.offsetHeight > 40) return nodo.offsetHeight;
      }
      const cab = this.altoCabecera(c);
      if (c.tipo_elemento === 'enumeracion') {
        return Math.max(88, cab + Math.max(1, (c.valores_enum || []).length) * 18 + 16);
      }
      const atrs = Math.max(1, (c.atributos || []).length) * 17;
      const mets = Math.max(1, (c.metodos || []).length) * 17;
      return Math.max(106, cab + atrs + mets + 26);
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

    geomRel(r) {
      const o = this.modelo.clases.find((c) => c.id === r.origen_id);
      const d = this.modelo.clases.find((c) => c.id === r.destino_id);
      if (!o || !d) {
        return { path: '', x1: 0, y1: 0, x2: 0, y2: 0, mx: 0, my: 0, ox: 0, oy: 0, dx: 0, dy: 0, rox: 0, roy: 0, rdx: 0, rdy: 0 };
      }
      const ro = { ...this.posicionVisual(o), w: this.anchoVisual(o), h: this.altoClase(o) };
      const rd = { ...this.posicionVisual(d), w: this.anchoVisual(d), h: this.altoClase(d) };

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
          ox: x1 + 14, oy: y1 - 6,
          dx: x2 - 8, dy: y2 - 12,
          rox: x1 + 14, roy: y1 + 14,
          rdx: x2 - 22, rdy: y2 - 24,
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
        return {
          path: `M ${x1} ${y1} L ${x2} ${y2}`,
          x1, y1, x2, y2,
          mx: (x1 + x2) / 2, my: (y1 + y2) / 2,
          ox: x1 + (x2 - x1) * 0.14, oy: y1 + (y2 - y1) * 0.14,
          dx: x1 + (x2 - x1) * 0.86, dy: y1 + (y2 - y1) * 0.86,
          rox: x1 + (x2 - x1) * 0.14, roy: y1 + (y2 - y1) * 0.14 + 14,
          rdx: x1 + (x2 - x1) * 0.86, rdy: y1 + (y2 - y1) * 0.86 + 14,
        };
      }

      // Enrutamiento ortogonal estilo draw.io con puertos N/S/E/O
      let x1, y1, x2, y2, path, mx, my, ox, oy, dx, dy;
      const horizontal = adx >= ady;
      if (horizontal) {
        const izqADer = dcx >= ocx;
        x1 = izqADer ? ro.x + ro.w : ro.x;
        x2 = izqADer ? rd.x : rd.x + rd.w;
        y1 = Math.max(ro.y + 14, Math.min(ro.y + ro.h - 14, ocy + off));
        y2 = Math.max(rd.y + 14, Math.min(rd.y + rd.h - 14, dcy + off));
        const midX = (x1 + x2) / 2 + off * 0.35;
        path = `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`;
        mx = midX;
        my = (y1 + y2) / 2;
        const dir = izqADer ? 1 : -1;
        ox = x1 + dir * 20; oy = y1 - 7;
        dx = x2 - dir * 22; dy = y2 - 7;
      } else {
        const arribaAbajo = dcy >= ocy;
        y1 = arribaAbajo ? ro.y + ro.h : ro.y;
        y2 = arribaAbajo ? rd.y : rd.y + rd.h;
        x1 = Math.max(ro.x + 18, Math.min(ro.x + ro.w - 18, ocx + off));
        x2 = Math.max(rd.x + 18, Math.min(rd.x + rd.w - 18, dcx + off));
        const midY = (y1 + y2) / 2 + off * 0.35;
        path = `M ${x1} ${y1} L ${x1} ${midY} L ${x2} ${midY} L ${x2} ${y2}`;
        mx = (x1 + x2) / 2;
        my = midY;
        const dir = arribaAbajo ? 1 : -1;
        ox = x1 + 12; oy = y1 + dir * 16;
        dx = x2 + 12; dy = y2 - dir * 10;
      }
      return {
        path, x1, y1, x2, y2, mx, my, ox, oy, dx, dy,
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
      const cursores = Object.values(this.cursoresRemotos || {});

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
            x: g.ox, y: g.oy, 'font-size': 11, 'font-weight': 700,
            'font-family': 'var(--fuente-mono)', fill: 'var(--color-primario-hover)',
          }, r.multiplicidad_origen));
        }
        if (r.multiplicidad_destino) {
          grupo.appendChild(crear('text', {
            x: g.dx, y: g.dy, 'font-size': 11, 'font-weight': 700,
            'font-family': 'var(--fuente-mono)', fill: 'var(--color-primario-hover)',
          }, r.multiplicidad_destino));
        }
        if (r.rol_origen) {
          grupo.appendChild(crear('text', {
            x: g.rox, y: g.roy, 'font-size': 10, 'font-style': 'italic', fill: 'var(--color-texto-suave)',
          }, `+${r.rol_origen}`));
        }
        if (r.rol_destino) {
          grupo.appendChild(crear('text', {
            x: g.rdx, y: g.rdy, 'font-size': 10, 'font-style': 'italic', fill: 'var(--color-texto-suave)',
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

      cursores.forEach((cur) => {
        const cg = crear('g', { transform: `translate(${cur.x},${cur.y})`, style: 'pointer-events:none;' });
        cg.appendChild(crear('circle', { cx: 0, cy: 0, r: 4.5, fill: 'var(--color-acento)' }));
        cg.appendChild(crear('rect', { x: 7, y: -8, width: 92, height: 17, rx: 8, fill: 'var(--color-acento)' }));
        cg.appendChild(crear('text', {
          x: 12, y: 4, 'font-size': 10, 'font-weight': 700, fill: '#02140d',
        }, String(cur.nombre || '').slice(0, 12)));
        frag.appendChild(cg);
      });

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
      if (this.modelo.clases.some(c => !this.puedeEditarElemento(c.id))) {
        window.mostrarToast('warning', 'Hay clases bloqueadas. Espera a que se liberen para reorganizar.');
        return;
      }
      const padres = new Set(this.modelo.relaciones.filter(r => ['herencia','realizacion'].includes(r.tipo)).map(r => r.destino_id));
      const ordenadas = [...this.modelo.clases].sort((a,b) =>
        (padres.has(a.id) ? 0 : 1) - (padres.has(b.id) ? 0 : 1) || a.nombre.localeCompare(b.nombre));
      const cols = Math.max(1, Math.ceil(Math.sqrt(ordenadas.length)));
      const columnas = Array(cols).fill(0);
      const filas = [];
      ordenadas.forEach((c,i) => {
        columnas[i % cols] = Math.max(columnas[i % cols], c.ancho || 230);
        const fila = Math.floor(i / cols);
        filas[fila] = Math.max(filas[fila] || 0, this.altoClase(c));
      });
      const posiciones = ordenadas.map((c,i) => ({
        c,
        x: 80 + columnas.slice(0,i%cols).reduce((a,b) => a+b+100,0),
        y: 60 + filas.slice(0,Math.floor(i/cols)).reduce((a,b) => a+b+100,0),
      }));
      if (posiciones.some(p => p.c.x !== p.x || p.c.y !== p.y)) {
        this._registrarHistorial();
        posiciones.forEach(p => {p.c.x = p.x; p.c.y = p.y;});
        this.programarGuardado('Reorganizó automáticamente el lienzo');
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
      if (this.punteroActivo !== null || (e.button !== 0 && e.button !== 1)) return false;
      if (e.button === 1) e.preventDefault?.();
      this.punteroActivo = e.pointerId ?? 1;
      return true;
    },

    _esPuntero(e) {
      return !e || this.punteroActivo === (e.pointerId ?? 1);
    },

    _quierePan(e) {
      return this.herramienta === 'mano' || this.espacioPulsado || e.button === 1;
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

    iniciarArrastreClase(e, c) {
      this._iniciarArrastre(e, 'clase', c);
    },

    iniciarArrastreNota(e, n) {
      this._iniciarArrastre(e, 'nota', n);
    },

    iniciarPan(e, forzar = false) {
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
      const ahora = Date.now();
      if (this.wsConectado && this.$refs?.zonaLienzo?.contains(e.target) && ahora - this._timerCursor > 120) {
        this._timerCursor = ahora;
        const p = this._coordsLienzo(e);
        this.enviarWs({tipo: 'CURSOR', x: Math.round(p.x), y: Math.round(p.y)});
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

    abrirChatDesdeBarra(canal) {
      this.pestanaDerecha = 'ia';
      if (this.canalChat === canal) {
        if (canal === 'grupal') this.noLeidosEquipo = 0;
        this.cargarHistorialIa(canal);
      } else {
        this.cambiarCanalChat(canal);
      }
      this.$nextTick(() => this.$refs.inputChatIa?.focus());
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

    async abrirPreviewXmi() {
      this.modalXmiAbierto = true;
      this.xmiListo = false;
      this.previewXmi = 'Generando XMI 1.1 compatible con Enterprise Architect…';
      try {
        await this.asegurarModeloGuardado();
        const res = await fetch(this.rutasApi.urlXmiPreview, {cache: 'no-store', headers: {'Accept': 'application/json'}});
        if (!res.headers.get('content-type')?.includes('application/json')) throw new Error(`Respuesta no válida (${res.status})`);
        const data = await res.json();
        if (!res.ok || !data.xmi) throw new Error(data.mensaje || `No se pudo exportar (${res.status}).`);
        this.previewXmi = data.xmi;
        this.xmiListo = true;
      } catch (error) {
        this.previewXmi = error?.message || 'No se pudo generar la vista previa XMI.';
      }
    },

    async copiarPreviewXmi() {
      if (this.tabXmi === 'xmi' && !this.xmiListo) return;
      const txt = this.tabXmi === 'xmi' ? this.previewXmi : JSON.stringify(this.modelo, null, 2);
      await navigator.clipboard.writeText(txt);
      window.mostrarToast('success', 'Copiado al portapapeles.');
    },

    // --- Asistente IA colaborativo (texto, voz, imagen y confirmaciones) ---
    async consultarSaludIa() {
      const url = (this.rutasApi && this.rutasApi.urlIaSalud) || this.$el?.dataset?.urlIaSalud;
      if (!url) return;
      try {
        const res = await fetch(url);
        if (res.ok) {
          const d = await res.json();
          this.proveedorIa = d.proveedor_activo || 'reglas';
        }
      } catch (_) {}
    },

    async cargarHistorialIa(canalObjetivo = null) {
      const canal = canalObjetivo || this.canalChat || 'grupal';
      const baseUrl = (this.rutasApi && this.rutasApi.urlIaChat) || this.$el?.dataset?.urlIaChat;
      if (!baseUrl) return false;
      const peticion = ++this._peticionesHistorialIa[canal];
      try {
        const res = await fetch(`${baseUrl}?canal=${encodeURIComponent(canal)}`, {cache: 'no-store'});
        if (res.ok) {
          const d = await res.json();
          if (peticion !== this._peticionesHistorialIa[canal]) return true;
          if (Array.isArray(d.participantes) && d.participantes.length) {
            this.participantesChat = d.participantes;
          }
          const lista = d.mensajes || [];
          this._cacheMensajesIa[canal] = lista;
          if (canal === this.canalChat) {
            this.mensajesIa = lista;
            this.$nextTick(() => this._bajarScrollChat());
          }
          return true;
        }
      } catch (_) {}
      return false;
    },

    _bajarScrollChat() {
      const lista = this.$refs.listaChatIa;
      if (lista) lista.scrollTop = lista.scrollHeight;
    },

    cambiarCanalChat(nuevoCanal) {
      if (this.canalChat === nuevoCanal) return;
      this.canalChat = nuevoCanal;
      this.mensajesIa = this._cacheMensajesIa[nuevoCanal] || [];
      this.mencionActiva = false;
      this.mencionFiltro = '';
      if (nuevoCanal === 'grupal') this.noLeidosEquipo = 0;
      this.cargarHistorialIa(nuevoCanal);
    },

    horaCorta(iso) {
      if (!iso) return '';
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) return '';
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    },

    iniciales(nombre) {
      const partes = String(nombre || 'U').trim().split(/\s+/).filter(Boolean);
      return partes.slice(0, 2).map((p) => p[0]).join('').toUpperCase() || 'U';
    },

    formatearTextoChat(texto) {
      const seguro = String(texto || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
      return seguro
        .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`\n]+)`/g, '<code style="padding:1px 5px;border-radius:5px;background:rgba(16,185,129,0.16);font-family:var(--fuente-mono);font-size:0.76rem;">$1</code>');
    },

    mencionesFiltradas() {
      const f = (this.mencionFiltro || '').toLowerCase();
      return (this.participantesChat || []).filter((p) => {
        if (!f) return true;
        return p.etiqueta.toLowerCase().includes(f) || p.nombre.toLowerCase().includes(f);
      });
    },

    alEscribirChat(ev) {
      if (this.canalChat !== 'grupal') {
        this.mencionActiva = false;
        return;
      }
      const el = ev.target;
      const pos = el.selectionStart || 0;
      const antes = this.entradaIa.slice(0, pos);
      const m = antes.match(/(?:^|\s)@([\wÀ-ÿ-]{0,24})$/);
      if (m) {
        this.mencionFiltro = m[1] || '';
        this.mencionIndice = 0;
        this.mencionActiva = this.mencionesFiltradas().length > 0;
      } else {
        this.mencionActiva = false;
      }
    },

    teclaChat(ev) {
      if (this.mencionActiva) {
        const lista = this.mencionesFiltradas();
        if (ev.key === 'ArrowDown') {
          ev.preventDefault();
          this.mencionIndice = (this.mencionIndice + 1) % Math.max(1, lista.length);
          return;
        }
        if (ev.key === 'ArrowUp') {
          ev.preventDefault();
          this.mencionIndice = (this.mencionIndice - 1 + lista.length) % Math.max(1, lista.length);
          return;
        }
        if (ev.key === 'Enter' || ev.key === 'Tab') {
          ev.preventDefault();
          if (lista[this.mencionIndice]) this.seleccionarMencion(lista[this.mencionIndice]);
          return;
        }
        if (ev.key === 'Escape') {
          ev.preventDefault();
          this.mencionActiva = false;
          return;
        }
      }
      if (ev.key === 'Enter' && !ev.shiftKey) {
        ev.preventDefault();
        this.enviarMensajeIa(false);
      }
    },

    seleccionarMencion(p) {
      const el = this.$refs.inputChatIa;
      const pos = el ? (el.selectionStart || this.entradaIa.length) : this.entradaIa.length;
      const antes = this.entradaIa.slice(0, pos);
      const despues = this.entradaIa.slice(pos);
      const reemplazado = antes.replace(/(^|\s)@[\wÀ-ÿ-]{0,24}$/, `$1@${p.etiqueta} `);
      this.entradaIa = reemplazado + despues;
      this.mencionActiva = false;
      this.mencionFiltro = '';
      this.$nextTick(() => {
        if (el) {
          el.focus();
          el.setSelectionRange(reemplazado.length, reemplazado.length);
        }
      });
    },

    insertarMencionIa() {
      const el = this.$refs.inputChatIa;
      if (!/@ia\b/i.test(this.entradaIa)) {
        this.entradaIa = `@IA ${this.entradaIa}`.trimStart();
      }
      this.mencionActiva = false;
      this.$nextTick(() => { if (el) el.focus(); });
    },

    async enviarMensajeIa(forzarIa = false) {
      const entrada = this.entradaIa.trim();
      if (!entrada || this.iaPensando) return;
      const canal = this.canalChat || 'privado';
      const esPrivado = canal === 'privado';
      const mencion = /(^|[^\w@])@ia\b/i.test(entrada);
      const consulta = esPrivado || forzarIa || mencion;
      const tipo = consulta ? 'consulta' : 'mensaje_equipo';
      const texto = (!esPrivado && forzarIa && !mencion) ? `@IA ${entrada}` : entrada;
      this.mencionActiva = false;
      this.iaPensando = true;
      this.iaConsultando = consulta;
      this.entradaIa = '';
      if (this.wsIa && this.wsIa.readyState === WebSocket.OPEN) {
        this.iaSolicitud = typeof globalThis.crypto?.randomUUID === 'function' ? globalThis.crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        this.iaEstado = consulta ? 'Pensando sobre tu diagrama…' : 'Enviando al equipo…';
        this.iaBorrador = '';
        this.iaPuedeCancelar = consulta;
        this.iaCancelando = false;
        try {
          this.wsIa.send(JSON.stringify({ tipo, canal, mensaje: texto, stream_id: this.iaSolicitud }));
        } catch (_) {
          this._limpiarConsultaIa();
          this.entradaIa = entrada;
          window.mostrarToast('error', 'No se pudo enviar la consulta.');
        }
        return;
      }
      try {
        const urlChat = (this.rutasApi && this.rutasApi.urlIaChat) || this.$el?.dataset?.urlIaChat;
        const res = await fetch(urlChat, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-CSRFToken': this.csrf() },
          body: JSON.stringify({ tipo, canal, mensaje: texto }),
        });
        const data = await res.json();
        if (!res.ok) {
          window.mostrarToast('error', data.mensaje || 'Error del asistente IA.');
          return;
        }
        await this.cargarHistorialIa(canal);
      } catch (_) {
        window.mostrarToast('error', 'Conexión de IA interrumpida. Revisa el historial antes de reintentar.');
      } finally {
        this.iaPensando = false;
        this.iaConsultando = false;
      }
    },

    async responderAccionesIa(solicitudId, decision) {
      const urlConfirmar = (this.rutasApi && this.rutasApi.urlIaConfirmar) || this.$el?.dataset?.urlIaConfirmar;
      const res = await fetch(urlConfirmar, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': this.csrf() },
        body: JSON.stringify({ solicitud_id: solicitudId, decision }),
      });
      const data = await res.json();
      if (!res.ok) {
        window.mostrarToast('error', data.mensaje || 'No se pudo procesar la confirmación.');
        return;
      }
      if (data.modelo) {
        this.fusionarModeloRemoto(data.modelo, data.revision);
        this.ejecutarValidacion();
      }
      window.mostrarToast('success', decision === 'confirmar' ? 'Cambios de la IA aplicados al lienzo.' : 'Propuesta rechazada.');
      await this.cargarHistorialIa();
    },

    alternarDictadoVoz() {
      // Vía principal: graba audio real con MediaRecorder y lo envía al backend /asistente-ia/voz/ (Gemini Transcribe / Whisper)
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia && typeof MediaRecorder !== 'undefined') {
        if (this.escuchandoVoz && this._mediaRecorder) {
          this._mediaRecorder.stop();
          this.escuchandoVoz = false;
          return;
        }
        navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
          const partes = [];
          const recorder = new MediaRecorder(stream);
          recorder.ondataavailable = (e) => { if (e.data.size > 0) partes.push(e.data); };
          recorder.onstop = async () => {
            stream.getTracks().forEach((t) => t.stop());
            const blob = new Blob(partes, { type: recorder.mimeType || 'audio/webm' });
            const fd = new FormData();
            fd.append('audio', blob, 'comando.webm');
            fd.append('canal', this.canalChat || 'privado');
            this.iaPensando = true;
            try {
              const urlVoz = (this.rutasApi && this.rutasApi.urlIaVoz) || this.$el?.dataset?.urlIaVoz;
              const res = await fetch(urlVoz, {
                method: 'POST',
                headers: { 'X-CSRFToken': this.csrf() },
                body: fd,
              });
              const data = await res.json();
              if (res.ok) {
                if (data.transcripcion) window.mostrarToast('info', `Voz: «${data.transcripcion}»`, 3000);
                await this.cargarHistorialIa();
              } else {
                window.mostrarToast('error', data.mensaje || 'No se pudo transcribir el audio.');
              }
            } finally {
              this.iaPensando = false;
            }
          };
          this._mediaRecorder = recorder;
          this.escuchandoVoz = true;
          window.mostrarToast('info', 'Grabando voz… pulsa de nuevo para transcribir.', 2500);
          recorder.start();
        }).catch(() => {
          window.mostrarToast('warning', 'Permite el acceso al micrófono para grabar tu comando.');
        });
        return;
      }

      // Respaldo: Web Speech API del navegador
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        window.mostrarToast('warning', 'Tu navegador no soporta captura de micrófono en este contexto.');
        return;
      }
      if (this.escuchandoVoz && this.reconocimientoVoz) {
        this.reconocimientoVoz.stop();
        this.escuchandoVoz = false;
        return;
      }
      const rec = new SR();
      rec.lang = 'es-ES';
      rec.interimResults = false;
      rec.onresult = (ev) => {
        const texto = ev.results[0][0].transcript;
        this.entradaIa = texto;
        this.escuchandoVoz = false;
        this.enviarMensajeIa(true);
      };
      rec.onerror = () => {
        this.escuchandoVoz = false;
        window.mostrarToast('warning', 'Permite el micrófono para dictar comandos de voz.');
      };
      rec.onend = () => { this.escuchandoVoz = false; };
      this.reconocimientoVoz = rec;
      this.escuchandoVoz = true;
      rec.start();
    },

    _optimizarImagenParaIa(archivo, maxLado = 1280, calidad = 0.86) {
      return new Promise((resolve) => {
        if (!archivo || !archivo.type || !archivo.type.startsWith('image/')) {
          resolve(archivo);
          return;
        }
        const url = URL.createObjectURL(archivo);
        const img = new Image();
        img.onload = () => {
          URL.revokeObjectURL(url);
          const w = img.naturalWidth || img.width;
          const h = img.naturalHeight || img.height;
          if (!w || !h || (w <= maxLado && h <= maxLado && archivo.size <= 220 * 1024)) {
            resolve(archivo);
            return;
          }
          const escala = Math.min(1, maxLado / Math.max(w, h));
          const canvas = document.createElement('canvas');
          canvas.width = Math.max(1, Math.round(w * escala));
          canvas.height = Math.max(1, Math.round(h * escala));
          const ctx = canvas.getContext('2d');
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          canvas.toBlob(
            (blob) => {
              if (!blob || blob.size >= archivo.size) {
                resolve(archivo);
                return;
              }
              const base = (archivo.name || 'diagrama').replace(/\.[^.]+$/, '');
              resolve(new File([blob], `${base}.jpg`, { type: 'image/jpeg' }));
            },
            'image/jpeg',
            calidad,
          );
        };
        img.onerror = () => {
          URL.revokeObjectURL(url);
          resolve(archivo);
        };
        img.src = url;
      });
    },

    seleccionarFotoIa(evento) {
      const archivo = evento.target.files[0];
      evento.target.value = '';
      if (!archivo) return;
      if (archivo.size > 10 * 1024 * 1024) { window.mostrarToast('error', 'La imagen supera 10 MB.'); return; }
      this.limpiarFotoIa();
      this.fotoIaOriginal = archivo;
      this.fotoIaArchivo = archivo;
      this.fotoIaPreview = URL.createObjectURL(archivo);
    },

    limpiarFotoIa() {
      if (this.fotoIaPreview) URL.revokeObjectURL(this.fotoIaPreview);
      this.fotoIaOriginal = null;
      this.fotoIaArchivo = null;
      this.fotoIaPreview = '';
      this.fotoIaGiro = 0;
      this.fotoIaManuscrito = false;
    },

    async ajustarFotoIa(giro, manuscrito) {
      if (!this.fotoIaOriginal || this.fotoIaPreparando) return;
      this.fotoIaPreparando = true;
      try {
        const archivo = await window.prepararFotoUml(this.fotoIaOriginal, giro, manuscrito);
        if (this.fotoIaPreview) URL.revokeObjectURL(this.fotoIaPreview);
        this.fotoIaArchivo = archivo;
        this.fotoIaPreview = URL.createObjectURL(archivo);
        this.fotoIaGiro = giro;
        this.fotoIaManuscrito = manuscrito;
      } catch (err) { window.mostrarToast('error', err.message || 'No se pudo preparar la foto.'); }
      finally { this.fotoIaPreparando = false; }
    },

    async subirImagenUml() {
      const archivo = this.fotoIaArchivo;
      if (!archivo || this.iaPensando || this.fotoIaPreparando) return;
      this.iaPensando = true;
      try {
        const fd = new FormData();
        fd.append('imagen', archivo);
        fd.append('canal', this.canalChat || 'privado');
        const urlImagen = (this.rutasApi && this.rutasApi.urlIaImagen) || this.$el?.dataset?.urlIaImagen;
        const res = await fetch(urlImagen, {
          method: 'POST',
          headers: { 'X-CSRFToken': this.csrf() },
          body: fd,
        });
        const data = await res.json();
        if (res.ok) {
          window.mostrarToast('success', `Imagen analizada: ${data.total_acciones} acciones propuestas. Revisa el chat.`);
          this.limpiarFotoIa();
          this.pestanaDerecha = 'ia';
          await this.cargarHistorialIa();
        } else {
          window.mostrarToast('error', data.mensaje || 'No se pudo analizar la imagen.');
        }
      } catch (_) {
        window.mostrarToast('error', 'No se pudo conectar con visión. Conservamos tu foto para reintentar.');
      } finally {
        this.iaPensando = false;
      }
    },
  }));
});
