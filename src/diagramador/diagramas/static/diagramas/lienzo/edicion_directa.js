// =====================================================================
// Editor contextual tipo Enterprise Architect / draw.io (edicion_directa.js)
// Propiedades modales para Clases, Relaciones UML 2.5 y Notas directamente
// sobre el lienzo, sin depender de una pestaña fija de Inspector.
// =====================================================================
document.addEventListener('alpine:init', () => {
  const copiar = (valor) => JSON.parse(JSON.stringify(valor));
  const identificador = /^[A-Za-z_][A-Za-z0-9_]*$/;
  const nuevoId = (prefijo) => `${prefijo}_${globalThis.crypto?.randomUUID?.() || Math.random().toString(36).slice(2)}`;
  const GRUPOS_TIPOS_ATRIBUTO = [
    { grupo: 'Texto', tipos: ['String', 'Text', 'Character'] },
    { grupo: 'Números y Moneda', tipos: ['Integer', 'Long', 'Double', 'Float', 'BigDecimal', 'Short'] },
    { grupo: 'Fecha y Hora', tipos: ['LocalDate', 'LocalDateTime', 'LocalTime'] },
    { grupo: 'Identificador y Lógico', tipos: ['UUID', 'Boolean'] },
    { grupo: 'Colecciones y Binario', tipos: ['List<String>', 'Set<String>', 'Map<String, Object>', 'byte[]'] },
  ];
  const GRUPOS_TIPOS_RETORNO = [
    { grupo: 'Sin retorno', tipos: ['void'] },
    ...GRUPOS_TIPOS_ATRIBUTO,
  ];
  const sugerirIdentificador = (crudo, pascal = false) => {
    const sinTildes = String(crudo || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
    const palabras = sinTildes.replace(/[^A-Za-z0-9_]+/g, ' ').trim().split(/\s+/).filter(Boolean);
    if (!palabras.length) return pascal ? 'Clase1' : 'campo';
    const unido = palabras.map((w, idx) => {
      if (idx === 0 && !pascal) return w[0].toLowerCase() + w.slice(1);
      return w[0].toUpperCase() + w.slice(1);
    }).join('');
    return /^[0-9]/.test(unido) ? `_${unido}` : unido;
  };

  Alpine.data('edicionDirectaUML', () => ({
    // --- Propiedades de Clase / Interfaz / Abstracta / Enumeración ---
    claseDirectaAbierta: false,
    claseDirecta: null,
    claseDirectaBase: null,
    tabClaseDirecta: 'general',
    soloLecturaClaseDirecta: false,
    errorClaseDirecta: '',
    mostrarOpcionesAvanzadasAtr: false,
    gruposTiposAtributo: GRUPOS_TIPOS_ATRIBUTO,
    gruposTiposRetorno: GRUPOS_TIPOS_RETORNO,

    tiposDelDiagrama() {
      const nombres = (this.modelo?.clases || []).map((c) => c.nombre).filter(Boolean);
      return [...new Set(nombres)].sort((a, b) => a.localeCompare(b));
    },

    catalogoTiposPlano(incluirVoid = false) {
      const grupos = incluirVoid ? this.gruposTiposRetorno : this.gruposTiposAtributo;
      return [...grupos.flatMap((g) => g.tipos), ...this.tiposDelDiagrama()];
    },

    esTipoCatalogo(tipo, incluirVoid = false) {
      const v = String(tipo || '').trim();
      return this.catalogoTiposPlano(incluirVoid).includes(v);
    },

    esNombreInvalido(texto, max = 80) {
      const limpio = String(texto || '').trim();
      return !limpio || limpio.length > max || !identificador.test(limpio);
    },

    hayNombresCorregibles() {
      const c = this.claseDirecta;
      if (!c) return false;
      if (this.esNombreInvalido(c.nombre, 100)) return true;
      if ((c.atributos || []).some((a) => this.esNombreInvalido(a.nombre, 80))) return true;
      if ((c.metodos || []).some((m) => this.esNombreInvalido(m.nombre, 80) || (m.parametros || []).some((p) => this.esNombreInvalido(p.nombre, 80)))) return true;
      if (c.tipo_elemento === 'enumeracion' && (c.valores_enum || []).some((v) => this.esNombreInvalido(v, 80))) return true;
      return false;
    },

    corregirNombresClaseDirecta() {
      const c = this.claseDirecta;
      if (!c || this.soloLecturaClaseDirecta) return;
      if (this.esNombreInvalido(c.nombre, 100)) {
        c.nombre = sugerirIdentificador(c.nombre, true);
      }
      const vistosAtr = new Set();
      for (const a of c.atributos || []) {
        if (this.esNombreInvalido(a.nombre, 80)) {
          let base = sugerirIdentificador(a.nombre, false);
          let cand = base;
          let k = 2;
          while (vistosAtr.has(cand.toLowerCase())) cand = `${base}${k++}`;
          a.nombre = cand;
        }
        vistosAtr.add(String(a.nombre || '').toLowerCase());
        if (!String(a.tipo || '').trim()) a.tipo = 'String';
      }
      for (const m of c.metodos || []) {
        if (this.esNombreInvalido(m.nombre, 80)) m.nombre = sugerirIdentificador(m.nombre, false);
        if (!String(m.tipo_retorno || '').trim()) m.tipo_retorno = 'void';
        for (const p of m.parametros || []) {
          if (this.esNombreInvalido(p.nombre, 80)) p.nombre = sugerirIdentificador(p.nombre, false);
          if (!String(p.tipo || '').trim()) p.tipo = 'String';
        }
      }
      if (c.tipo_elemento === 'enumeracion') {
        c.valores_enum = (c.valores_enum || []).map((v) =>
          this.esNombreInvalido(v, 80) ? sugerirIdentificador(v, true).toUpperCase() : v
        );
      }
      this.errorClaseDirecta = this.validarClaseDirecta(c);
    },

    // --- Propiedades de Relación UML 2.5 ---
    relacionDirectaAbierta: false,
    relacionDirecta: null,
    relacionDirectaBase: null,
    soloLecturaRelacionDirecta: false,
    errorRelacionDirecta: '',

    // --- Propiedades de Nota UML ---
    notaDirectaAbierta: false,
    notaDirecta: null,
    notaDirectaBase: null,
    soloLecturaNotaDirecta: false,

    abrirClaseDirecta(id, tabInicial = 'general', autoAccion = null) {
      const clase = this.modelo.clases.find((c) => c.id === id);
      if (!clase) return;
      const editable = this.puedeEditarElemento(id);
      if (!editable && !this.puedeEditar && this.bloqueoDeOtro && this.bloqueoDeOtro(id)) {
        // Permite abrir en modo solo lectura para consultar propiedades.
      }
      this.seleccionarElemento('clase', id);
      this.claseDirectaBase = copiar(clase);
      this.claseDirecta = copiar(clase);
      this.claseDirecta.atributos ||= [];
      this.claseDirecta.metodos ||= [];
      this.claseDirecta.valores_enum ||= [];
      this.soloLecturaClaseDirecta = !editable;
      this.errorClaseDirecta = '';
      this.mostrarOpcionesAvanzadasAtr = false;
      this.tabClaseDirecta = this.claseDirecta.tipo_elemento === 'enumeracion' && tabInicial !== 'general'
        ? 'enum'
        : (tabInicial || 'general');
      if (editable && autoAccion === 'nuevo_atributo' && this.claseDirecta.tipo_elemento !== 'enumeracion') {
        this.nuevoAtributoDirecto();
        this.tabClaseDirecta = 'atributos';
      } else if (editable && autoAccion === 'nuevo_metodo' && this.claseDirecta.tipo_elemento !== 'enumeracion') {
        this.nuevoMetodoDirecto();
        this.tabClaseDirecta = 'metodos';
      }
      this.claseDirectaAbierta = true;
      this.$nextTick(() => this.$refs.nombreClaseDirecta?.focus());
    },

    cerrarClaseDirecta() {
      this.claseDirectaAbierta = false;
      this.errorClaseDirecta = '';
    },

    nuevoAtributoDirecto() {
      const usados = new Set(this.claseDirecta.atributos.map((a) => a.nombre));
      let n = 1;
      while (usados.has(`campo${n}`)) n++;
      this.claseDirecta.atributos.push({
        id: nuevoId('atr'),
        nombre: `campo${n}`,
        tipo: 'String',
        visibilidad: '-',
        requerido: false,
        es_clave_primaria: false,
        es_estatico: false,
      });
    },

    nuevoMetodoDirecto() {
      const usados = new Set(this.claseDirecta.metodos.map((m) => m.nombre));
      let n = 1;
      while (usados.has(`operacion${n}`)) n++;
      this.claseDirecta.metodos.push({
        id: nuevoId('met'),
        nombre: `operacion${n}`,
        tipo_retorno: 'void',
        visibilidad: '+',
        es_estatico: false,
        es_abstracto: false,
        parametros: [],
        especificacion: null,
      });
    },

    nuevoParametroDirecto(metodo) {
      metodo.parametros ||= [];
      const usados = new Set(metodo.parametros.map((p) => p.nombre));
      let n = 1;
      while (usados.has(`parametro${n}`)) n++;
      metodo.parametros.push({ nombre: `parametro${n}`, tipo: 'String', requerido: true });
    },

    abrirReglasDesdeDirecta(metodo) {
      if (!this.claseDirecta || !metodo) return;
      // Primero persiste los cambios válidos actuales para que el modal de reglas trabaje sobre la clase real.
      const idClase = this.claseDirecta.id;
      const idMet = metodo.id;
      if (!this.soloLecturaClaseDirecta) {
        this.guardarClaseDirecta();
        if (this.errorClaseDirecta) return;
      } else {
        this.cerrarClaseDirecta();
      }
      const claseReal = this.modelo.clases.find((c) => c.id === idClase);
      const metReal = claseReal && (claseReal.metodos || []).find((m) => m.id === idMet);
      if (claseReal && metReal && typeof this.abrirModalMetodo === 'function') {
        this.abrirModalMetodo(claseReal, metReal);
      }
    },

    validarClaseDirecta(clase) {
      const nombreValido = (s, max) => typeof s === 'string' && s.length <= max && identificador.test(s);
      const tipoValido = (t) => typeof t === 'string' && t.trim() && t.length <= 80;
      if (!nombreValido(clase.nombre, 100)) {
        return `El nombre de clase «${clase.nombre || '(vacío)'}» debe ser un identificador UML válido sin espacios ni tildes (ej. «${sugerirIdentificador(clase.nombre, true)}»).`;
      }
      if (this.modelo.clases.some((c) => c.id !== clase.id && c.nombre.toLowerCase() === clase.nombre.toLowerCase())) {
        return 'Ya existe una clase con ese nombre.';
      }
      const atributos = new Set();
      for (const a of clase.atributos) {
        if (!nombreValido(a.nombre, 80)) {
          return `El atributo «${a.nombre || '(vacío)'}» no es un identificador válido (sin espacios ni tildes, p. ej. «${sugerirIdentificador(a.nombre, false)}»).`;
        }
        if (!tipoValido(a.tipo)) {
          return `Define un tipo de dato válido para el atributo «${a.nombre}».`;
        }
        if (atributos.has(a.nombre.toLowerCase())) return `No puede haber dos atributos con el mismo nombre («${a.nombre}»).`;
        atributos.add(a.nombre.toLowerCase());
      }
      const firmas = new Set();
      for (const m of clase.metodos) {
        if (!nombreValido(m.nombre, 80)) {
          return `El método «${m.nombre || '(vacío)'}» no es un identificador válido (ej. «${sugerirIdentificador(m.nombre, false)}»).`;
        }
        if (!tipoValido(m.tipo_retorno)) return `Define un tipo de retorno válido para el método «${m.nombre}».`;
        const nombres = new Set();
        for (const p of m.parametros || []) {
          if (!nombreValido(p.nombre, 80)) return `El parámetro «${p.nombre || '(vacío)'}» de «${m.nombre}» no es un identificador válido.`;
          if (!tipoValido(p.tipo)) return `Define un tipo válido para el parámetro «${p.nombre}».`;
          if (nombres.has(p.nombre.toLowerCase())) return `El método «${m.nombre}» tiene dos parámetros con el mismo nombre («${p.nombre}»).`;
          nombres.add(p.nombre.toLowerCase());
        }
        const firma = `${m.nombre}(${(m.parametros || []).map((p) => p.tipo.trim()).join(',')})`;
        if (firmas.has(firma)) return `Ya existe un método con esa firma («${firma}»).`;
        firmas.add(firma);
      }
      if (clase.tipo_elemento === 'enumeracion') {
        if (clase.valores_enum.some((v) => !nombreValido(v, 80))) return 'Los valores de la enumeración deben ser identificadores sin espacios ni tildes (ej. ACTIVO).';
        if (new Set(clase.valores_enum).size !== clase.valores_enum.length) return 'No se admiten valores de enumeración repetidos.';
      }
      return '';
    },

    guardarClaseDirecta() {
      const borrador = copiar(this.claseDirecta);
      const indice = this.modelo.clases.findIndex((c) => c.id === borrador.id);
      if (indice < 0 || !this.puedeEditarElemento(borrador.id) || !this._igual(this.modelo.clases[indice], this.claseDirectaBase)) {
        this.errorClaseDirecta = 'La clase cambió o ya no tienes permiso. Cierra y vuelve a abrir la edición.';
        return;
      }
      borrador.nombre = borrador.nombre.trim();
      borrador.estereotipo = String(borrador.estereotipo || '').trim();
      borrador.descripcion = String(borrador.descripcion || '').trim();
      for (const a of borrador.atributos) {
        a.nombre = a.nombre.trim();
        a.tipo = a.tipo.trim();
      }
      for (const m of borrador.metodos) {
        m.nombre = m.nombre.trim();
        m.tipo_retorno = m.tipo_retorno.trim();
        for (const p of m.parametros || []) {
          p.nombre = p.nombre.trim();
          p.tipo = p.tipo.trim();
        }
      }
      borrador.valores_enum = borrador.valores_enum.map((v) => v.trim()).filter(Boolean);
      this.errorClaseDirecta = this.validarClaseDirecta(borrador);
      if (this.errorClaseDirecta) return;
      if (!this._igual(this.modelo.clases[indice], borrador)) {
        this._registrarHistorial();
        this.modelo.clases[indice] = borrador;
        this.programarGuardado(`Editó clase ${borrador.nombre}`, borrador.id);
      }
      this.cerrarClaseDirecta();
    },

    // --- Propiedades de Relación UML 2.5 (Enterprise Architect / draw.io) ---
    abrirRelacionDirecta(id) {
      const rel = (this.modelo.relaciones || []).find((r) => r.id === id);
      if (!rel) return;
      this.seleccionarElemento('relacion', id);
      this.relacionDirectaBase = copiar(rel);
      this.relacionDirecta = copiar(rel);
      this.relacionDirecta.clase_asociativa_id ||= '';
      this.soloLecturaRelacionDirecta = !this.puedeEditar;
      this.errorRelacionDirecta = '';
      this.relacionDirectaAbierta = true;
    },

    cerrarRelacionDirecta() {
      this.relacionDirectaAbierta = false;
      this.errorRelacionDirecta = '';
    },

    invertirRelacionDirecta() {
      if (!this.relacionDirecta || this.soloLecturaRelacionDirecta) return;
      const r = this.relacionDirecta;
      [r.origen_id, r.destino_id] = [r.destino_id, r.origen_id];
      [r.multiplicidad_origen, r.multiplicidad_destino] = [r.multiplicidad_destino, r.multiplicidad_origen];
      [r.rol_origen, r.rol_destino] = [r.rol_destino, r.rol_origen];
    },

    guardarRelacionDirecta() {
      if (!this.relacionDirecta || this.soloLecturaRelacionDirecta) return;
      const borrador = copiar(this.relacionDirecta);
      if (borrador.origen_id === borrador.destino_id && ['herencia', 'realizacion'].includes(borrador.tipo)) {
        this.errorRelacionDirecta = 'Una clase no puede heredar ni implementarse a sí misma.';
        return;
      }
      borrador.etiqueta = String(borrador.etiqueta || '').trim();
      borrador.multiplicidad_origen = String(borrador.multiplicidad_origen || '').trim();
      borrador.multiplicidad_destino = String(borrador.multiplicidad_destino || '').trim();
      borrador.rol_origen = String(borrador.rol_origen || '').trim();
      borrador.rol_destino = String(borrador.rol_destino || '').trim();
      borrador.clase_asociativa_id = borrador.clase_asociativa_id || null;
      const idx = this.modelo.relaciones.findIndex((r) => r.id === borrador.id);
      if (idx < 0) {
        this.errorRelacionDirecta = 'La relación ya no existe.';
        return;
      }
      if (!this._igual(this.modelo.relaciones[idx], borrador)) {
        this._registrarHistorial();
        this.modelo.relaciones[idx] = borrador;
        this.programarGuardado(`Editó relación (${borrador.tipo})`);
      }
      this.cerrarRelacionDirecta();
    },

    eliminarRelacionDirecta() {
      if (!this.relacionDirecta || this.soloLecturaRelacionDirecta) return;
      this.seleccionarElemento('relacion', this.relacionDirecta.id);
      this.cerrarRelacionDirecta();
      this.eliminarRelacionActual();
    },

    // --- Propiedades de Nota UML ---
    abrirNotaDirecta(id) {
      const nota = (this.modelo.notas || []).find((n) => n.id === id);
      if (!nota) return;
      this.seleccionarElemento('nota', id);
      this.notaDirectaBase = copiar(nota);
      this.notaDirecta = copiar(nota);
      this.soloLecturaNotaDirecta = !this.puedeEditar;
      this.notaDirectaAbierta = true;
    },

    cerrarNotaDirecta() {
      this.notaDirectaAbierta = false;
    },

    guardarNotaDirecta() {
      if (!this.notaDirecta || this.soloLecturaNotaDirecta) return;
      const borrador = copiar(this.notaDirecta);
      borrador.texto = String(borrador.texto || '').trim() || 'Nota UML';
      const idx = this.modelo.notas.findIndex((n) => n.id === borrador.id);
      if (idx >= 0 && !this._igual(this.modelo.notas[idx], borrador)) {
        this._registrarHistorial();
        this.modelo.notas[idx] = borrador;
        this.programarGuardado('Editó nota UML');
      }
      this.cerrarNotaDirecta();
    },

    eliminarNotaDirecta() {
      if (!this.notaDirecta || this.soloLecturaNotaDirecta) return;
      this.seleccionarElemento('nota', this.notaDirecta.id);
      this.cerrarNotaDirecta();
      this.eliminarNotaActual();
    },
  }));
});
