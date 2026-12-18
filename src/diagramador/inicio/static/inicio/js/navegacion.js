// =====================================================================
// DIAGRAMADOR UML · navegacion.js
// Componentes Alpine para navegación móvil, campanita y menú de usuario
// =====================================================================

document.addEventListener('alpine:init', () => {
  Alpine.data('menuNavegacion', () => ({
    abierto: false,
    toggle() {
      this.abierto = !this.abierto;
    },
    cerrar() {
      this.abierto = false;
    },
  }));

  Alpine.data('campanaNotificaciones', (urlResumen, csrf) => ({
    abierto: false,
    csrf: csrf || '',
    total: 0,
    noLeidas: 0,
    invitaciones: [],
    notificaciones: [],
    urlMarcarTodas: '',
    urlBandeja: '/colaboracion/invitaciones/',
    _timer: null,
    _ws: null,

    iniciar() {
      this.cargar();
      this._timer = setInterval(() => this.cargar(), 15000);
      document.addEventListener('visibilitychange', () => {
        if (!document.hidden) this.cargar();
      });
      this.conectarWs();
    },
    conectarWs() {
      if (typeof WebSocket === 'undefined') return;
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      try {
        this._ws = new WebSocket(`${proto}//${window.location.host}/ws/notificaciones/`);
      } catch (_) {
        return;
      }
      this._ws.onmessage = (evento) => {
        try {
          const data = JSON.parse(evento.data);
          if (data.tipo === 'NOTIFICACION_NUEVA') {
            this.cargar();
            if (typeof window.mostrarToast === 'function' && data.titulo) {
              window.mostrarToast('info', data.titulo, 5000);
            }
          }
        } catch (_) {}
      };
      this._ws.onclose = (evento) => {
        if (![4401, 4403].includes(evento.code)) {
          setTimeout(() => this.conectarWs(), 4000);
        }
      };
    },
    async cargar() {
      if (!urlResumen) return;
      try {
        const res = await fetch(urlResumen, { cache: 'no-store', headers: { Accept: 'application/json' } });
        if (!res.ok) return;
        const data = await res.json();
        this.total = Number(data.total || 0);
        this.noLeidas = Number(data.no_leidas || 0);
        this.invitaciones = Array.isArray(data.invitaciones) ? data.invitaciones : [];
        this.notificaciones = Array.isArray(data.notificaciones) ? data.notificaciones : [];
        if (data.url_marcar_todas) this.urlMarcarTodas = data.url_marcar_todas;
        if (data.url_bandeja) this.urlBandeja = data.url_bandeja;
      } catch (_) {}
    },
    async abrirNotificacion(n) {
      const destino = n.enlace || this.urlBandeja;
      if (!n.leida && n.url_leida) {
        try {
          await fetch(n.url_leida, {
            method: 'POST',
            keepalive: true,
            headers: { 'X-CSRFToken': this.csrf, Accept: 'application/json' },
          });
        } catch (_) {}
      }
      window.location.href = destino;
    },
    alternar() {
      this.abierto = !this.abierto;
      if (this.abierto) this.cargar();
    },
    async marcarTodasLeidas() {
      if (!this.urlMarcarTodas) return;
      try {
        await fetch(this.urlMarcarTodas, {
          method: 'POST',
          headers: { 'X-CSRFToken': this.csrf },
        });
        await this.cargar();
      } catch (_) {}
    },
  }));

  Alpine.data('menuUsuario', () => ({
    abierto: false,
    temaSiguiente() {
      const actual = document.documentElement.getAttribute('data-theme') || localStorage.getItem('diagramador_tema') || 'dark';
      const nuevo = actual === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', nuevo);
      localStorage.setItem('diagramador_tema', nuevo);
    },
    nombreTema() {
      const tema = document.documentElement.getAttribute('data-theme') || localStorage.getItem('diagramador_tema') || 'dark';
      return tema === 'light' ? 'Claro' : 'Obsidiana';
    },
  }));
});
