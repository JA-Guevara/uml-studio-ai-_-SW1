// =====================================================================
// DIAGRAMADOR UML · global.js
// Componentes Alpine globales, Toasts, Modal de confirmación y dinamismo
// =====================================================================

document.addEventListener('alpine:init', () => {
  // Manejador individual de Toast
  Alpine.data('toast', () => ({
    visible: true,
    init() {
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
      window.addEventListener('pageshow', () => {
        this.enviando = false;
      });
    }
  }));

  // Modal global de confirmación (reemplaza window.confirm)
  Alpine.data('modalConfirmacion', () => ({
    abierto: false,
    titulo: 'Confirmar acción',
    descripcion: '',
    etiquetaConfirmar: 'Confirmar',
    peligroso: false,
    _resolver: null,
    init() {
      window.addEventListener('diagramador:confirmar', (evento) => {
        const d = evento.detail || {};
        this.titulo = d.titulo || 'Confirmar acción';
        this.descripcion = d.descripcion || '';
        this.etiquetaConfirmar = d.etiquetaConfirmar || 'Confirmar';
        this.peligroso = Boolean(d.peligroso);
        this._resolver = d.resolver || null;
        this.abierto = true;
        this.$nextTick(() => {
          if (this.$refs.btnCancelar) this.$refs.btnCancelar.focus();
        });
      });
    },
    confirmar() {
      this.abierto = false;
      if (this._resolver) this._resolver(true);
      this._resolver = null;
    },
    cancelar() {
      if (!this.abierto) return;
      this.abierto = false;
      if (this._resolver) this._resolver(false);
      this._resolver = null;
    }
  }));
});

// Helper Promise para abrir el modal de confirmación desde cualquier módulo
window.pedirConfirmacion = function(opciones) {
  return new Promise((resolver) => {
    window.dispatchEvent(
      new CustomEvent('diagramador:confirmar', {
        detail: { ...opciones, resolver }
      })
    );
  });
};

// Interceptar formularios declarativos con data-confirmar="..."
document.addEventListener('submit', async (evento) => {
  const form = evento.target;
  if (!(form instanceof HTMLFormElement)) return;
  const texto = form.dataset.confirmar;
  if (!texto || form.dataset.confirmado === '1') return;
  evento.preventDefault();
  const aceptado = await window.pedirConfirmacion({
    titulo: form.dataset.confirmarTitulo || '¿Confirmar acción?',
    descripcion: texto,
    etiquetaConfirmar: form.dataset.confirmarBoton || 'Sí, continuar',
    peligroso: form.dataset.confirmarPeligro !== '0',
  });
  if (aceptado) {
    form.dataset.confirmado = '1';
    form.submit();
  }
});

// Función global para disparar Toasts dinámicamente desde JS
window.mostrarToast = function(tipo, mensaje, duracion = 5000) {
  const contenedor = document.querySelector('.toasts');
  if (!contenedor) return;

  const iconoId = tipo === 'success' ? '#i-check' : (tipo === 'info' ? '#i-circulo' : '#i-alerta');
  const toast = document.createElement('div');
  toast.className = `toast toast--${tipo} toast-entra`;
  toast.setAttribute('role', 'status');

  const p = document.createElement('p');
  p.textContent = String(mensaje);

  toast.innerHTML = `
    <svg class="icono" aria-hidden="true"><use href="/static/inicio/img/iconos.svg${iconoId}"></use></svg>
  `;
  toast.appendChild(p);

  const btn = document.createElement('button');
  btn.className = 'toast__cerrar';
  btn.type = 'button';
  btn.setAttribute('aria-label', 'Cerrar aviso');
  btn.innerHTML = `<svg class="icono icono--sm"><use href="/static/inicio/img/iconos.svg#i-cerrar"></use></svg>`;
  toast.appendChild(btn);

  contenedor.appendChild(toast);

  const cerrarToast = () => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(-10px) scale(0.95)';
    setTimeout(() => toast.remove(), 250);
  };

  btn.addEventListener('click', cerrarToast);
  if (duracion > 0) {
    setTimeout(cerrarToast, duracion);
  }
};

// Tolerancia a fallos en validación HTMX en vivo
document.addEventListener('htmx:responseError', (event) => {
  console.warn('Error de red en petición HTMX:', event.detail);
});

// Restauración de tema desde localStorage
(function() {
  const tema = localStorage.getItem('diagramador_tema');
  if (tema && (tema === 'dark' || tema === 'light')) {
    document.documentElement.setAttribute('data-theme', tema);
  }
})();
