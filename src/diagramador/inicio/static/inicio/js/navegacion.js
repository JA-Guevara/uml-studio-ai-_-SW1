// =====================================================================
// DIAGRAMADOR UML · navegacion.js
// Componentes Alpine para navegación móvil y menú de usuario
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

  Alpine.data('menuUsuario', () => ({
    abierto: false,
    temaSiguiente() {
      const guardado = localStorage.getItem('diagramador_tema');
      let nuevo = 'dark';
      if (guardado === 'dark') {
        nuevo = 'light';
      } else if (guardado === 'light') {
        nuevo = 'sistema';
      } else {
        nuevo = 'dark';
      }

      if (nuevo === 'sistema') {
        document.documentElement.removeAttribute('data-theme');
        localStorage.removeItem('diagramador_tema');
      } else {
        document.documentElement.setAttribute('data-theme', nuevo);
        localStorage.setItem('diagramador_tema', nuevo);
      }
    },
    nombreTema() {
      const tema = localStorage.getItem('diagramador_tema');
      if (!tema) return 'Sistema';
      return tema === 'dark' ? 'Oscuro' : 'Claro';
    }
  }));
});
