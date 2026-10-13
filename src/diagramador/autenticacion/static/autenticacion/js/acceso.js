// =====================================================================
// DIAGRAMADOR UML · acceso.js
// Componentes Alpine para formularios de inicio de sesión y registro
// =====================================================================

document.addEventListener('alpine:init', () => {
  // Manejo de visibilidad de contraseña y aviso de Bloq Mayús
  Alpine.data('campoPassword', () => ({
    visible: false,
    mayus: false,
    revisarMayus(e) {
      if (e && e.getModifierState) {
        this.mayus = e.getModifierState('CapsLock');
      }
    },
    alternar() {
      this.visible = !this.visible;
      const input = this.$el.querySelector('input');
      if (input) {
        input.type = this.visible ? 'text' : 'password';
        input.focus();
      }
    }
  }));

  // Medidor interactivo de fortaleza de contraseña
  Alpine.data('fortalezaPassword', () => ({
    nivel: 0,
    reglas: [
      { texto: 'Al menos 8 caracteres', ok: false },
      { texto: 'No solo números', ok: false },
      { texto: 'Mezcla letras y números o símbolos', ok: false },
      { texto: 'No se parece a tu nombre ni a tu correo', ok: false },
    ],
    texto: '—',
    evaluar(valor) {
      const p = valor || '';
      const form = this.$el.closest('form');
      const nombreInput = form ? form.querySelector('[name=nombre]') : null;
      const correoInput = form ? form.querySelector('[name=correo]') : null;

      const nombre = nombreInput ? nombreInput.value.toLowerCase().trim() : '';
      const correo = correoInput ? correoInput.value.toLowerCase().trim() : '';
      const partes = [
        ...nombre.split(/\s+/),
        correo.split('@')[0]
      ].filter(x => x && x.length >= 3);

      const q = p.toLowerCase();
      const parecido = partes.some(x => q.includes(x));

      this.reglas = [
        { texto: 'Al menos 8 caracteres', ok: p.length >= 8 },
        { texto: 'No solo números', ok: p.length > 0 && !/^\d+$/.test(p) },
        { texto: 'Mezcla letras y números o símbolos', ok: /[a-zA-Z]/.test(p) && /[^a-zA-Z]/.test(p) },
        { texto: 'No se parece a tu nombre ni a tu correo', ok: p.length > 0 && !parecido },
      ];

      const cumplidas = p ? this.reglas.filter(r => r.ok).length : 0;
      let nivelCalculado = cumplidas;

      if (p.length >= 12 && cumplidas === 4) {
        nivelCalculado = 4;
      } else if (cumplidas === 4) {
        nivelCalculado = 3;
      }

      if (p && nivelCalculado === 0) {
        nivelCalculado = 1;
      }

      this.nivel = nivelCalculado;
      const textos = ['—', 'Débil', 'Regular', 'Buena', 'Fuerte'];
      this.texto = textos[this.nivel] || '—';
    }
  }));

  // Validación de coincidencia instantánea de confirmación
  Alpine.data('coincidenciaPassword', () => ({
    password: '',
    confirmacion: '',
    leer(e) {
      if (e.target.name === 'password') {
        this.password = e.target.value;
      } else if (e.target.name === 'confirmacion') {
        this.confirmacion = e.target.value;
      }
    },
    get estado() {
      if (!this.confirmacion) return '';
      return this.confirmacion === this.password ? 'ok' : 'error';
    }
  }));
});
