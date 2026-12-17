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

    iniciar() {
      this.cargar();
      this._timer = setInterval(() => this.cargar(), 30000);
    },
    async cargar() {
      if (!urlResumen) return;
      try {
        const res = await fetch(urlResumen, { headers: { Accept: 'application/json' } });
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
