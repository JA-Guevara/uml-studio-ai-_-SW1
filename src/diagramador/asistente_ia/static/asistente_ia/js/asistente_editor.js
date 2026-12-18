// =====================================================================
// ASISTENTE IA · asistente_ia/static/asistente_ia/js/asistente_editor.js
// Estado y métodos del panel del asistente dentro del lienzo (CU09, CU10):
// chat privado y grupal, menciones, voz, foto a UML y confirmación de acciones.
// Se mezcla en el componente Alpine 'editorUML' de diagramas/lienzo/editor_uml.js.
// =====================================================================

globalThis.asistenteEditorUML = () => ({
    // Asistente IA Dual (Personal 1-a-1 + Chat Grupal estilo WhatsApp con @IA) y Tour
    proveedorIa: 'gemini',
    saludIa: { vision_disponible: false, whisper_disponible: false },
    canalChat: 'grupal',
    mensajesIa: [],
    _cacheMensajesIa: { grupal: [], privado: [] },
    _peticionesHistorialIa: { grupal: 0, privado: 0 },
    participantesChat: [
      { id: 'ia', nombre: 'IA · Asistente UML', etiqueta: 'IA', rol: 'asistente', es_ia: true },
    ],
    noLeidosEquipo: 0,
    _avisoMencionIaMostrado: false,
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

    esMotorLocalIa() {
      const p = String(this.proveedorIa || '').toLowerCase();
      return p.includes('ollama') || p.includes('lmstudio') || p.includes('local:');
    },

    etiquetaMotorIa() {
      if (this.iaConsultando) return 'IA pensando…';
      const p = String(this.proveedorIa || '').toLowerCase();
      if (p.includes('ollama') || p.includes('lmstudio') || p.includes('local:')) return 'IA · RTX Local';
      if (p.includes('gemini') || p.includes('openai')) return 'IA · Gemini Nube';
      return 'IA · Reglas';
    },

    vistaPreviaPropuestaIa() {
      const lista = this.mensajesIa || [];
      let pendiente = null;
      for (let i = lista.length - 1; i >= 0; i--) {
        const m = lista[i];
        if (m && m.estado_acciones === 'pendiente' && Array.isArray(m.acciones) && m.acciones.length > 0) {
          pendiente = m;
          break;
        }
      }
      if (!pendiente) return null;

      const reales = (this.modelo && Array.isArray(this.modelo.clases)) ? this.modelo.clases : [];
      let maxX = 120;
      let minY = 90;
      if (reales.length) {
        maxX = Math.max(...reales.map((c) => Number(c.x || 0) + Number(c.ancho || 230)));
        minY = Math.min(...reales.map((c) => Number(c.y || 80)));
      }
      const baseX = maxX + 90;
      const baseY = Math.max(70, minY);

      const clasesNuevas = [];
      const modificadas = {};
      const eliminadas = {};
      const porNombre = {};
      reales.forEach((c) => {
        if (c && c.nombre) {
          porNombre[c.nombre.trim().toLowerCase()] = {
            cx: Number(c.x || 0) + Number(c.ancho || 230) / 2,
            cy: Number(c.y || 0) + 75,
          };
        }
      });

      const acciones = pendiente.acciones || [];
      acciones.forEach((ac, idx) => {
        const tipo = String(ac?.tipo || '').toLowerCase();
        const datos = (ac && typeof ac.datos === 'object' && ac.datos) ? ac.datos : {};
        if (tipo === 'crear_clase') {
          const nombre = String(datos.nombre || datos.className || 'NuevaClase').trim();
          const clave = nombre.toLowerCase();
          if (!porNombre[clave]) {
            const col = clasesNuevas.length % 2;
            const fila = Math.floor(clasesNuevas.length / 2);
            const x = typeof datos.x === 'number' ? datos.x : (baseX + col * 270);
            const y = typeof datos.y === 'number' ? datos.y : (baseY + fila * 210);
            const nodo = {
              key: `${pendiente.solicitud_id}-cls-${idx}`,
              nombre,
              tipo_elemento: String(datos.tipo_elemento || 'clase'),
              atributos: Array.isArray(datos.atributos) ? datos.atributos : [],
              metodos: Array.isArray(datos.metodos) ? datos.metodos : [],
              x,
              y,
            };
            clasesNuevas.push(nodo);
            porNombre[clave] = { cx: x + 115, cy: y + 70 };
          }
        } else if (['agregar_atributo', 'agregar_metodo', 'eliminar_atributo', 'eliminar_metodo', 'especificar_metodo'].includes(tipo)) {
          const nom = String(datos.clase || datos.className || datos.tabla || '').trim().toLowerCase();
          if (nom) {
            if (!modificadas[nom]) modificadas[nom] = [];
            modificadas[nom].push(ac.explicacion || tipo);
          }
        } else if (tipo === 'renombrar_clase') {
          const nom = String(datos.actual || datos.clase || '').trim().toLowerCase();
          if (nom) {
            if (!modificadas[nom]) modificadas[nom] = [];
            modificadas[nom].push(`→ ${datos.nuevo || datos.nuevo_nombre || ''}`);
          }
        } else if (tipo === 'eliminar_clase') {
          const nom = String(datos.clase || datos.nombre || '').trim().toLowerCase();
          if (nom) eliminadas[nom] = true;
        }
      });

      const relacionesNuevas = [];
      acciones.forEach((ac, idx) => {
        const tipo = String(ac?.tipo || '').toLowerCase();
        if (tipo !== 'crear_relacion') return;
        const datos = (ac && typeof ac.datos === 'object' && ac.datos) ? ac.datos : {};
        const oNom = String(datos.origen || datos.source || '').trim().toLowerCase();
        const dNom = String(datos.destino || datos.target || '').trim().toLowerCase();
        const p1 = porNombre[oNom];
        const p2 = porNombre[dNom];
        if (p1 && p2) {
          relacionesNuevas.push({
            key: `${pendiente.solicitud_id}-rel-${idx}`,
            x1: p1.cx,
            y1: p1.cy,
            x2: p2.cx,
            y2: p2.cy,
            mx: (p1.cx + p2.cx) / 2,
            my: (p1.cy + p2.cy) / 2 - 8,
            etiqueta: `${datos.tipo || 'asociacion'}${datos.multiplicidad_destino ? ' (' + datos.multiplicidad_destino + ')' : ''}`,
          });
        }
      });

      return {
        solicitud_id: pendiente.solicitud_id,
        total_acciones: acciones.length,
        clasesNuevas,
        relacionesNuevas,
        modificadas,
        eliminadas,
      };
    },

    claseModificadaPorIa(clase) {
      const vp = this.vistaPreviaPropuestaIa();
      if (!vp || !clase?.nombre) return false;
      return Boolean(vp.modificadas[clase.nombre.trim().toLowerCase()]);
    },

    claseEliminadaPorIa(clase) {
      const vp = this.vistaPreviaPropuestaIa();
      if (!vp || !clase?.nombre) return false;
      return Boolean(vp.eliminadas[clase.nombre.trim().toLowerCase()]);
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
          if (data.motor) this.proveedorIa = data.motor;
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


    // --- Asistente IA colaborativo (texto, voz, imagen y confirmaciones) ---
    async consultarSaludIa() {
      const url = (this.rutasApi && this.rutasApi.urlIaSalud) || this.$el?.dataset?.urlIaSalud;
      if (!url) return;
      try {
        const res = await fetch(url);
        if (res.ok) {
          const d = await res.json();
          this.proveedorIa = d.proveedor_activo || 'reglas';
          this.saludIa = d;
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
      if (tipo === 'mensaje_equipo' && !this._avisoMencionIaMostrado) {
        const humanos = (this.participantesChat || []).filter((p) => !p.es_ia);
        if (humanos.length <= 1) {
          this._avisoMencionIaMostrado = true;
          window.mostrarToast?.('info', 'Mensaje guardado en el chat grupal. Para hablar con la IA escribe @IA o cambia a «Mi IA (Privado)».', 4500);
        }
      }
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
});
