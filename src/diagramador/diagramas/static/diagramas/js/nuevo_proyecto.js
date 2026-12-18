// =====================================================================
// DIAGRAMADOR UML 2.5 · nuevo_proyecto.js
// Asistente de creación de proyectos en 2 pasos (Origen + Equipo/Roles/QR)
// =====================================================================

document.addEventListener('alpine:init', () => {
  Alpine.data('nuevoProyectoWizard', () => ({
    modalNuevo: false,
    paso: 1,
    modo: 'plantilla',
    titulo: '',
    descripcion: '',
    plantilla: 'vacio',
    enviando: false,
    errorPaso: '',
    nombreImagen: '',
    previewImagen: '',
    originalImagen: null,
    giroImagen: 0,
    manuscritoImagen: false,
    preparandoImagen: false,
    nombreXmi: '',
    camaraActiva: false,
    errorCamara: '',
    _stream: null,
    promptIa: '',
    dictando: false,

    // Paso 2: Roles, equipo e invitaciones iniciales + QR opcional
    accesoInicial: 'privado',
    invitados: [],
    nuevoCorreo: '',
    nuevoRol: 'editor',
    errorInvitado: '',
    sugerenciasUsuarios: [],
    _timerBusquedaUsuario: null,
    generarQr: false,
    tipoEnlace: 'unirse_colaboracion',
    rolEnlace: 'editor',
    diasEnlace: 14,
    abrirEnAcceso: false,
    verMatriz: false,

    init() {
      const ds = this.$el ? this.$el.dataset : {};
      if (ds.modoNuevo) this.modo = ds.modoNuevo;
      if (ds.abrirNuevo === '1') this.modalNuevo = true;
    },

    abrirModal(m = 'plantilla') {
      this.modo = m || 'plantilla';
      this.paso = 1;
      this.errorPaso = '';
      this.errorInvitado = '';
      this.modalNuevo = true;
    },

    cerrarModal() {
      this.detenerCamara();
      this.modalNuevo = false;
    },

    cambiarModo(m) {
      if (m !== 'imagen') this.detenerCamara();
      this.modo = m;
      this.errorPaso = '';
    },

    validarPaso1() {
      this.errorPaso = '';
      if (this.modo === 'imagen' && this.preparandoImagen) {
        this.errorPaso = 'Espera a que termine de preparar la foto.';
        return false;
      }
      if ((this.modo === 'plantilla' || this.modo === 'ia') && this.titulo.trim().length < 2) {
        this.errorPaso = 'Escribe un título de al menos 2 caracteres para el proyecto.';
        return false;
      }
      if (this.modo === 'imagen' && !this.previewImagen) {
        this.errorPaso = 'Sube una imagen o captura una foto con la cámara.';
        return false;
      }
      if (this.modo === 'imagen' && this.$refs.inputImagen?.files?.[0]?.size > 10 * 1024 * 1024) {
        this.errorPaso = 'La imagen supera 10 MB.';
        return false;
      }
      if (this.modo === 'xmi' && !this.nombreXmi) {
        this.errorPaso = 'Selecciona un archivo .xmi o .xml para importar.';
        return false;
      }
      if (this.modo === 'ia' && this.promptIa.trim().length < 4) {
        this.errorPaso = 'Describe brevemente las clases o el sistema que deseas generar.';
        return false;
      }
      return true;
    },

    irPaso2() {
      if (!this.validarPaso1()) return;
      this.detenerCamara();
      this.paso = 2;
    },

    buscarUsuariosPlataforma() {
      clearTimeout(this._timerBusquedaUsuario);
      const q = (this.nuevoCorreo || '').trim();
      this._timerBusquedaUsuario = setTimeout(async () => {
        try {
          const res = await fetch(`/autenticacion/usuarios/buscar/?q=${encodeURIComponent(q)}`, { cache: 'no-store' });
          if (!res.ok) return;
          const data = await res.json();
          const ya = new Set(this.invitados.map((i) => i.correo.toLowerCase()));
          this.sugerenciasUsuarios = (data.usuarios || []).filter((u) => !ya.has(String(u.correo || '').toLowerCase()));
        } catch (_) {}
      }, 160);
    },

    elegirUsuarioSugerido(u) {
      if (!u || !u.correo) return;
      const correo = String(u.correo).trim().toLowerCase();
      if (!this.invitados.some((i) => i.correo === correo)) {
        this.invitados.push({ correo, nombre: u.nombre || correo, rol: this.nuevoRol });
      }
      this.nuevoCorreo = '';
      this.errorInvitado = '';
      this.accesoInicial = 'equipo';
      this.sugerenciasUsuarios = this.sugerenciasUsuarios.filter((x) => x.correo.toLowerCase() !== correo);
    },

    agregarInvitado() {
      this.errorInvitado = '';
      const correo = this.nuevoCorreo.trim().toLowerCase();
      if (!correo || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(correo)) {
        if (this.sugerenciasUsuarios.length === 1) {
          this.elegirUsuarioSugerido(this.sugerenciasUsuarios[0]);
          return;
        }
        this.errorInvitado = 'Elige un usuario de la lista o ingresa un correo electrónico válido.';
        return;
      }
      if (this.invitados.some((i) => i.correo === correo)) {
        this.errorInvitado = 'Ese correo ya está en la lista de invitados.';
        return;
      }
      this.invitados.push({ correo, rol: this.nuevoRol });
      this.nuevoCorreo = '';
      this.sugerenciasUsuarios = [];
      this.accesoInicial = 'equipo';
    },

    quitarInvitado(idx) {
      this.invitados.splice(idx, 1);
    },

    async abrirCamara() {
      this.errorCamara = '';
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        this.errorCamara = 'Tu navegador no permite acceso directo a la cámara. Usa Subir imagen.';
        return;
      }
      try {
        this._stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' } },
          audio: false,
        });
        this.camaraActiva = true;
        this.$nextTick(() => {
          if (this.$refs.videoCamara) this.$refs.videoCamara.srcObject = this._stream;
        });
      } catch (_) {
        this.errorCamara = 'No se pudo activar la cámara (revisa permisos o sube una imagen).';
      }
    },

    detenerCamara() {
      if (this._stream) {
        this._stream.getTracks().forEach((t) => t.stop());
        this._stream = null;
      }
      this.camaraActiva = false;
    },

    _optimizarImagen(archivo, maxLado = 1280, calidad = 0.86) {
      return new Promise((resolve) => {
        if (!archivo || !archivo.type || !archivo.type.startsWith('image/')) {
          resolve({ archivo, optimizada: false });
          return;
        }
        const url = URL.createObjectURL(archivo);
        const img = new Image();
        img.onload = () => {
          URL.revokeObjectURL(url);
          const w = img.naturalWidth || img.width;
          const h = img.naturalHeight || img.height;
          if (!w || !h || (w <= maxLado && h <= maxLado && archivo.size <= 220 * 1024)) {
            resolve({ archivo, optimizada: false });
            return;
          }
          const escala = Math.min(1, maxLado / Math.max(w, h));
          const nw = Math.max(1, Math.round(w * escala));
          const nh = Math.max(1, Math.round(h * escala));
          const canvas = document.createElement('canvas');
          canvas.width = nw;
          canvas.height = nh;
          const ctx = canvas.getContext('2d');
          ctx.fillStyle = '#ffffff';
          ctx.fillRect(0, 0, nw, nh);
          ctx.drawImage(img, 0, 0, nw, nh);
          canvas.toBlob(
            (blob) => {
              if (!blob || blob.size >= archivo.size) {
                resolve({ archivo, optimizada: false });
                return;
              }
              const base = (archivo.name || 'diagrama').replace(/\.[^.]+$/, '');
              const nuevo = new File([blob], `${base}.jpg`, { type: 'image/jpeg' });
              resolve({ archivo: nuevo, optimizada: true });
            },
            'image/jpeg',
            calidad,
          );
        };
        img.onerror = () => {
          URL.revokeObjectURL(url);
          resolve({ archivo, optimizada: false });
        };
        img.src = url;
      });
    },

    capturarFoto() {
      const video = this.$refs.videoCamara;
      const canvas = this.$refs.canvasCamara;
      if (!video || !canvas) return;
      const vw = video.videoWidth || 1280;
      const vh = video.videoHeight || 720;
      const escala = Math.min(1, 1280 / Math.max(vw, vh));
      canvas.width = Math.round(vw * escala);
      canvas.height = Math.round(vh * escala);
      canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(
        (blob) => {
          if (!blob) return;
          const archivo = new File([blob], 'captura-diagrama.jpg', { type: 'image/jpeg' });
          this.originalImagen = archivo;
          this.giroImagen = 0;
          this.manuscritoImagen = false;
          const dt = new DataTransfer();
          dt.items.add(archivo);
          if (this.$refs.inputImagen) this.$refs.inputImagen.files = dt.files;
          if (this.previewImagen) URL.revokeObjectURL(this.previewImagen);
          this.previewImagen = URL.createObjectURL(archivo);
          this.nombreImagen = `${archivo.name} (${Math.max(1, Math.round(archivo.size / 1024))} KB · lista)`;
          this.errorPaso = '';
          this.detenerCamara();
        },
        'image/jpeg',
        0.86,
      );
    },

    async alElegirImagen(ev) {
      const original = ev.target.files && ev.target.files[0];
      if (!original) return;
      this.detenerCamara();
      this.originalImagen = original;
      this.giroImagen = 0;
      this.manuscritoImagen = false;
      if (this.previewImagen) URL.revokeObjectURL(this.previewImagen);
      this.previewImagen = URL.createObjectURL(original);
      this.nombreImagen = `${original.name} (${Math.max(1, Math.round(original.size / 1024))} KB)`;
      this.errorPaso = '';
      if (original.size > 10 * 1024 * 1024) this.errorPaso = 'La imagen supera 10 MB.';
    },

    async ajustarFoto(giro, manuscrito) {
      if (!this.originalImagen || this.preparandoImagen) return;
      this.preparandoImagen = true;
      try {
        const archivo = await window.prepararFotoUml(this.originalImagen, giro, manuscrito);
        const dt = new DataTransfer(); dt.items.add(archivo);
        this.$refs.inputImagen.files = dt.files;
        URL.revokeObjectURL(this.previewImagen);
        this.previewImagen = URL.createObjectURL(archivo);
        this.giroImagen = giro;
        this.manuscritoImagen = manuscrito;
        this.nombreImagen = `${archivo.name} (${Math.round(archivo.size / 1024)} KB)`;
        this.errorPaso = '';
      } catch (err) { this.errorPaso = err.message || 'No se pudo preparar la imagen.'; }
      finally { this.preparandoImagen = false; }
    },

    limpiarImagen() {
      if (this.previewImagen) URL.revokeObjectURL(this.previewImagen);
      this.previewImagen = '';
      this.originalImagen = null;
      this.giroImagen = 0;
      this.manuscritoImagen = false;
      this.nombreImagen = '';
      if (this.$refs.inputImagen) this.$refs.inputImagen.value = '';
    },

    dictarPrompt() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) {
        if (window.mostrarToast) {
          window.mostrarToast('warning', 'El dictado rápido no está disponible en este navegador; escribe tu descripción.');
        }
        return;
      }
      const rec = new SR();
      rec.lang = 'es-ES';
      this.dictando = true;
      rec.onresult = (e) => {
        const txt = e.results[0][0].transcript;
        this.promptIa = (this.promptIa ? `${this.promptIa} ` : '') + txt;
      };
      rec.onend = () => { this.dictando = false; };
      rec.onerror = () => { this.dictando = false; };
      rec.start();
    },

    enviarProyecto(ev) {
      if (!this.validarPaso1()) {
        ev.preventDefault();
        this.paso = 1;
        return;
      }
      const correoPendiente = this.nuevoCorreo.trim();
      if (correoPendiente && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(correoPendiente)) {
        this.agregarInvitado();
      }
      this.detenerCamara();
      this.enviando = true;
    },
  }));
});
