// =====================================================================
// DIAGRAMADOR UML · global.js
// Componentes Alpine globales, Toasts y utilidades de dinamismo
// =====================================================================

document.addEventListener('alpine:init', () => {
  // Manejador individual de Toast
  Alpine.data('toast', () => ({
    visible: true,
    init() {
      // Auto-cierre a los 6 segundos si no se cierra manualmente
      setTimeout(() => {
        this.visible = false;
      }, 6000);
    },
    cerrar() {
      this.visible = false;
    }
  }));

  // Manejador de estado de envío para formularios
  Alpine.data('formularioEnvio', () => ({
    enviando: false,
    init() {
      // Si el usuario regresa con el botón "Atrás" del navegador, reactivar el botón
      window.addEventListener('pageshow', () => {
        this.enviando = false;
      });
    }
  }));
});

// Función global para disparar Toasts / Quick Alerts dinámicamente desde JS
window.mostrarToast = function(tipo, mensaje, duracion = 5000) {
  const contenedor = document.querySelector('.toasts');
  if (!contenedor) return;

  const iconoId = tipo === 'success' ? '#i-check' : (tipo === 'info' ? '#i-circulo' : '#i-alerta');
  const toast = document.createElement('div');
  toast.className = `toast toast--${tipo} toast-entra`;
  toast.setAttribute('role', 'status');
  toast.innerHTML = `
    <svg class="icono" aria-hidden="true"><use href="/static/inicio/img/iconos.svg${iconoId}"></use></svg>
    <p>${mensaje}</p>
    <button class="toast__cerrar" type="button" aria-label="Cerrar aviso">
      <svg class="icono icono--sm"><use href="/static/inicio/img/iconos.svg#i-cerrar"></use></svg>
    </button>
  `;

  contenedor.appendChild(toast);

  // Animación de entrada
  requestAnimationFrame(() => {
    toast.classList.remove('toast-desde');
  });

  const cerrarToast = () => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(-10px) scale(0.95)';
    setTimeout(() => toast.remove(), 250);
  };

  toast.querySelector('.toast__cerrar').addEventListener('click', cerrarToast);
  if (duracion > 0) {
    setTimeout(cerrarToast, duracion);
  }
};

// Tolerancia a fallos en validación HTMX en vivo
document.addEventListener('htmx:responseError', (event) => {
  // En caso de error de red en validación en vivo, permitimos que el formulario principal continúe
  console.warn('Validación en segundo plano no disponible en este momento:', event.detail);
});

// Restauración de tema desde localStorage
(function() {
  const tema = localStorage.getItem('diagramador_tema');
  if (tema && (tema === 'dark' || tema === 'light')) {
    document.documentElement.setAttribute('data-theme', tema);
  }
})();
