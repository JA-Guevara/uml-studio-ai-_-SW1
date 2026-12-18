const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');

let crearEditor;
vm.runInNewContext(require('./fuente_editor.cjs')(), {
  document: { addEventListener: (_, cb) => cb() },
  Alpine: { data: (_, factory) => { crearEditor = factory; } },
  setTimeout: () => 1,
  clearTimeout: () => {},
  WebSocket: { OPEN: 1 },
  window: { mostrarToast: () => {} },
});

const copia = x => JSON.parse(JSON.stringify(x));
const modelo = () => ({ esquema_version: 2, clases: [{ id: 'a', nombre: 'A' }, { id: 'b', nombre: 'B' }],
  relaciones: [{ id: 'r', origen_id: 'a', destino_id: 'b' }], notas: [{ id: 'n', texto: 'Original' }], metadatos: {} });
function editor() {
  const e = crearEditor();
  e.modelo = modelo(); e.modeloBase = modelo(); e.revision = 7; e.puedeEditar = true;
  return e;
}

test('chat humano, mención y botón IA usan tipos de mensaje distintos', async () => {
  const e = editor(); const enviados = [];
  e.wsIa = {readyState: 1, send: s => enviados.push(JSON.parse(s))};
  e.entradaIa = 'Revisemos el modelo'; await e.enviarMensajeIa();
  assert.equal(enviados[0].tipo, 'mensaje_equipo');
  assert.equal(e.iaPuedeCancelar, false);
  e._limpiarConsultaIa();
  e.entradaIa = '@IA revisa el modelo'; await e.enviarMensajeIa();
  assert.equal(enviados[1].tipo, 'consulta'); assert.equal(e.iaPuedeCancelar, true);
  e._limpiarConsultaIa();
  e.entradaIa = 'Explica herencia'; await e.enviarMensajeIa(true);
  assert.equal(enviados[2].tipo, 'consulta'); assert.equal(enviados[2].mensaje, '@IA Explica herencia');
});

test('una asociación repetida selecciona la existente sin agregar otra', () => {
  const e = editor(); e.modelo.relaciones[0].tipo = 'asociacion';
  e.modelo.relaciones[0].etiqueta = 'realiza';
  e.herramienta = 'rel:asociacion'; e.origenRelacionId = 'b';
  let seleccion; e.seleccionarElemento = (...args) => { seleccion = args; };
  e.programarGuardado = () => { assert.fail('No se debe guardar un duplicado'); };
  e.clicClase({id: 'a'});
  assert.equal(e.modelo.relaciones.length, 1);
  assert.deepEqual(seleccion, ['relacion', 'r']);
  assert.equal(e.herramienta, 'seleccionar');
});

test('el borrador IA no finaliza ni altera la consulta de otra persona', async () => {
  const e = editor(); e.iaSolicitud = 'mi-consulta'; e.iaPensando = true;
  let recargas = 0; e.cargarHistorialIa = () => { recargas++; };
  e.procesarEventoIa({evento: 'fragmento', stream_id: 'mi-consulta', texto: 'Hola'});
  assert.equal(e.iaBorrador, 'Hola'); assert.equal(e.iaPensando, true);
  e.procesarEventoIa({evento: 'fragmento', stream_id: 'otra-persona', texto: 'No mostrar'});
  assert.equal(e.iaBorrador, 'Hola');
  await e.procesarEventoIa({evento: 'final', stream_id: 'otra-persona', mensaje_ia_id: '1'});
  assert.equal(e.iaPensando, true); assert.equal(recargas, 1);
  await e.procesarEventoIa({evento: 'final', stream_id: 'mi-consulta', mensaje_ia_id: '2'});
  assert.equal(e.iaPensando, false); assert.equal(e.iaBorrador, ''); assert.equal(recargas, 2);
});

test('la respuesta final no desaparece mientras se recupera el historial', async () => {
  const e = editor(); e.iaSolicitud = 'mi-consulta'; e.iaPensando = true;
  let resolver;
  e.cargarHistorialIa = () => new Promise(resolve => { resolver = resolve; });
  const resultado = e.procesarEventoIa({evento: 'final', stream_id: 'mi-consulta', respuesta: 'Respuesta final', canal: 'privado'});
  assert.equal(e.iaPensando, true);
  assert.equal(e.iaBorrador, 'Respuesta final');
  assert.equal(e.iaPuedeCancelar, false);
  resolver(true);
  await resultado;
  assert.equal(e.iaPensando, false);
  assert.equal(e.iaBorrador, '');
});

test('el borrador se limpia al rotar proveedor y cancelar no mezcla fragmentos', () => {
  const e = editor(); e.iaSolicitud = 'consulta'; e.iaPensando = true;
  e.procesarEventoIa({evento: 'fragmento', stream_id: 'consulta', texto: 'Primero'});
  e.procesarEventoIa({evento: 'reinicio', stream_id: 'consulta', motor: 'reglas'});
  assert.equal(e.iaBorrador, '');
  e.procesarEventoIa({evento: 'cancelando', stream_id: 'consulta'});
  e.procesarEventoIa({evento: 'fragmento', stream_id: 'consulta', texto: 'Tardío'});
  assert.equal(e.iaBorrador, '');
  e.procesarEventoIa({evento: 'cancelado', stream_id: 'consulta'});
  assert.equal(e.iaSolicitud, null); assert.equal(e.iaPensando, false);
});

test('fusiona todas las clases, notas y relaciones locales con ediciones remotas independientes', () => {
  const e = editor();
  e.modelo.clases[0].nombre = 'Local A';
  e.modelo.notas[0].texto = 'Nota local';
  e.modelo.relaciones.push({ id: 'nueva' });
  const remoto = modelo(); remoto.clases[1].nombre = 'Remoto B';
  e.fusionarModeloRemoto(remoto, 8);
  assert.deepEqual(copia(e.modelo.clases.map(c => c.nombre)), ['Local A', 'Remoto B']);
  assert.equal(e.modelo.notas[0].texto, 'Nota local');
  assert.equal(e.modelo.relaciones.length, 2);
  assert.equal(e.conflictosEdicion.length, 0);
  const delta = e._deltaModelo(e.modeloBase, e.modelo);
  assert.equal(delta.clases.guardar.length, 1);
  assert.equal(delta.clases.guardar[0].id, 'a');
  assert.equal(delta.notas.guardar[0].id, 'n');
});

test('una eliminación remota incompatible no resucita automáticamente una clase', () => {
  const e = editor(); e.modelo.clases[0].nombre = 'Local';
  const remoto = modelo(); remoto.clases.shift();
  e.fusionarModeloRemoto(remoto, 8);
  assert.equal(e.conflictosEdicion.length, 1);
  assert.equal(e.modelo.clases.find(c => c.id === 'a').nombre, 'Local');
  e.resolverConflictos(false);
  assert.equal(e.modelo.clases.some(c => c.id === 'a'), false);
  assert.equal(e.conflictosEdicion.length, 0);
});

test('el borrado local no se pierde si cambia otro elemento remotamente', () => {
  const e = editor(); e.modelo.notas = [];
  const remoto = modelo(); remoto.clases[1].nombre = 'Remoto';
  e.fusionarModeloRemoto(remoto, 8);
  assert.equal(e.modelo.notas.length, 0);
  assert.equal(e.modelo.clases[1].nombre, 'Remoto');
  assert.deepEqual(copia(e._deltaModelo(e.modeloBase, e.modelo).notas.eliminar), ['n']);
});

test('ignora mensajes WebSocket obsoletos', () => {
  const e = editor(); e.modelo.clases[0].nombre = 'Local';
  e.fusionarModeloRemoto(modelo(), 6);
  assert.equal(e.revision, 7);
  assert.equal(e.modelo.clases[0].nombre, 'Local');
});

test('edición simultánea en la misma clase exige una decisión explícita', () => {
  const e = editor(); e.modelo.clases[0].nombre = 'Local';
  const remoto = modelo(); remoto.clases[0].nombre = 'Remoto';
  e.fusionarModeloRemoto(remoto, 8);
  assert.equal(e.conflictosEdicion.length, 1);
  assert.equal(e.modelo.clases[0].nombre, 'Local');
  e.resolverConflictos(true);
  assert.equal(e.conflictosEdicion.length, 0);
  assert.equal(e._deltaModelo(e.modeloBase, e.modelo).clases.guardar[0].nombre, 'Local');
});

test('enrutamiento ortogonal, auto-asociación e inversión de relación funcionan estilo draw.io', () => {
  const e = editor();
  e.modelo.clases[0].x = 40; e.modelo.clases[0].y = 40;
  e.modelo.clases[1].x = 420; e.modelo.clases[1].y = 80;
  const rel = e.modelo.relaciones[0];
  rel.tipo = 'dirigida';
  rel.multiplicidad_origen = '1';
  rel.multiplicidad_destino = '0..*';
  rel.rol_origen = 'padre';
  rel.rol_destino = 'hijos';

  const g = e.geomRel(rel);
  assert.ok(g.path.startsWith('M ') && g.path.includes(' L '));

  // Auto-asociación (misma clase origen y destino)
  const auto = e.geomRel({ id: 'r-auto', origen_id: 'a', destino_id: 'a', tipo: 'asociacion' });
  assert.equal(auto.path.split('L ').length, 5);

  // Invertir relación intercambia extremos, multiplicidades y roles
  e.seleccionadoId = rel.id;
  e.tipoSeleccion = 'relacion';
  e.programarGuardado = () => {};
  e.invertirRelacionActual();
  assert.equal(rel.origen_id, 'b');
  assert.equal(rel.destino_id, 'a');
  assert.equal(rel.multiplicidad_origen, '0..*');
  assert.equal(rel.rol_destino, 'padre');
});

test('chat dual (Mi IA privado sin @IA + menciones @ WhatsApp en grupal) y patrones UML', async () => {
  const e = editor();
  const enviados = [];
  e.wsIa = { readyState: 1, send: (s) => enviados.push(JSON.parse(s)) };
  e.cargarHistorialIa = () => {};
  e.programarGuardado = () => {};
  e.seleccionarElemento = () => {};
  e.$refs = { inputChatIa: { selectionStart: 4, focus: () => {}, setSelectionRange: () => {} } };
  e.$nextTick = (cb) => cb();

  // Canal privado consulta directo a la IA sin prefijar @IA
  e.cambiarCanalChat('privado');
  e.entradaIa = 'Crea clase Pago';
  await e.enviarMensajeIa(false);
  assert.equal(enviados[0].canal, 'privado');
  assert.equal(enviados[0].tipo, 'consulta');
  assert.equal(enviados[0].mensaje, 'Crea clase Pago');
  e._limpiarConsultaIa();

  // Autocompletado de menciones @ en canal grupal
  e.cambiarCanalChat('grupal');
  e.participantesChat = [
    { id: 'ia', nombre: 'IA · Asistente UML', etiqueta: 'IA', rol: 'asistente', es_ia: true },
    { id: 'u2', nombre: 'Carlos Perez', etiqueta: 'Carlos', rol: 'editor', es_ia: false },
  ];
  e.entradaIa = 'Hola @i';
  e.alEscribirChat({ target: { selectionStart: 7 } });
  assert.equal(e.mencionActiva, true);
  assert.equal(e.mencionesFiltradas().length, 1);
  assert.equal(e.mencionesFiltradas()[0].etiqueta, 'IA');
  e.$refs.inputChatIa.selectionStart = 7;
  e.seleccionarMencion(e.mencionesFiltradas()[0]);
  assert.equal(e.entradaIa, 'Hola @IA ');
  assert.equal(e.mencionActiva, false);

  // Patrones rápidos draw.io
  const clasesAntes = e.modelo.clases.length;
  const relAntes = e.modelo.relaciones.length;
  e.insertarPatronUml('maestro_detalle', 100, 100);
  assert.equal(e.modelo.clases.length, clasesAntes + 2);
  assert.equal(e.modelo.relaciones.length, relAntes + 1);
});

test('autoOrdenar preserva jerarquía topológica y geomRel rodea obstáculos sin cruzar cajas', () => {
  const e = editor();
  e.programarGuardado = () => {};
  e.ajustarVista = () => {};
  e.modelo.clases = [
    { id: 'c_adelanto', nombre: 'Adelanto', x: 10, y: 10, ancho: 230, atributos: [{ id: 'a1', nombre: 'id', tipo: 'UUID', visibilidad: '-' }], metodos: [] },
    { id: 'c_cliente', nombre: 'Cliente', x: 20, y: 20, ancho: 230, atributos: [{ id: 'a2', nombre: 'ci', tipo: 'String', visibilidad: '-' }], metodos: [] },
    { id: 'c_cuota', nombre: 'Cuota', x: 30, y: 30, ancho: 230, atributos: [{ id: 'a3', nombre: 'monto', tipo: 'BigDecimal', visibilidad: '-' }], metodos: [] },
    { id: 'c_estado', nombre: 'EstadoVenta', x: 40, y: 40, ancho: 230, atributos: [{ id: 'a4', nombre: 'nombre', tipo: 'String', visibilidad: '-' }], metodos: [] },
    { id: 'c_trans', nombre: 'Transaccion', x: 50, y: 50, ancho: 230, atributos: [{ id: 'a5', nombre: 'tipo', tipo: 'String', visibilidad: '-' }], metodos: [] },
    { id: 'c_venta', nombre: 'Venta', x: 60, y: 60, ancho: 230, atributos: [{ id: 'a6', nombre: 'total', tipo: 'BigDecimal', visibilidad: '-' }], metodos: [] },
  ];
  e.modelo.relaciones = [
    { id: 'r1', origen_id: 'c_venta', destino_id: 'c_cuota', tipo: 'asociacion', multiplicidad_origen: '1', multiplicidad_destino: '1..*' },
    { id: 'r2', origen_id: 'c_venta', destino_id: 'c_cliente', tipo: 'asociacion', multiplicidad_origen: '1', multiplicidad_destino: '1' },
    { id: 'r3', origen_id: 'c_venta', destino_id: 'c_estado', tipo: 'asociacion', multiplicidad_origen: '1', multiplicidad_destino: '1..1' },
    { id: 'r4', origen_id: 'c_venta', destino_id: 'c_trans', tipo: 'asociacion', multiplicidad_origen: '1', multiplicidad_destino: '1..1' },
    { id: 'r5', origen_id: 'c_trans', destino_id: 'c_adelanto', tipo: 'asociacion', multiplicidad_origen: '1..1', multiplicidad_destino: '1..1' },
  ];

  e.autoOrdenar();
  const pos = Object.fromEntries(e.modelo.clases.map((c) => [c.nombre, c]));
  assert.ok(pos.Venta.y < pos.Transaccion.y && pos.Transaccion.y < pos.Adelanto.y);
  assert.equal(pos.Cliente.y, pos.EstadoVenta.y);
  assert.equal(pos.Cuota.y, pos.Transaccion.y);
  // Adelanto queda centrado exactamente bajo su padre Transaccion
  assert.equal(Math.round(pos.Adelanto.x), Math.round(pos.Transaccion.x));

  // Si tres clases quedan en fila horizontal y los extremos se conectan, el cable rodea la del medio sin cruzarla
  e.modelo.clases = [
    { id: 'izq', nombre: 'EstadoVenta', x: 80, y: 200, ancho: 220, atributos: [], metodos: [] },
    { id: 'med', nombre: 'Transaccion', x: 400, y: 200, ancho: 220, atributos: [], metodos: [] },
    { id: 'der', nombre: 'Venta', x: 720, y: 200, ancho: 220, atributos: [], metodos: [] },
  ];
  e.modelo.relaciones = [{ id: 'r_salto', origen_id: 'izq', destino_id: 'der', tipo: 'asociacion', multiplicidad_origen: '1', multiplicidad_destino: '1' }];
  const g = e.geomRel(e.modelo.relaciones[0]);
  const rMed = e._rectClase(e.modelo.clases[1]);
  assert.ok(g.my < rMed.y || g.my > rMed.y + rMed.h);
});

test('edición directa inline estilo StarUML y atajos de cursor V/H', () => {
  const e = editor();
  e.programarGuardado = () => {};
  e.$nextTick = () => {};
  const clase = e.modelo.clases[0];
  clase.atributos = [];
  clase.metodos = [];

  // Renombrar clase inline
  e.iniciarEdicionInline('nombre', clase);
  e.edicionInline.valor = 'Factura Venta';
  e.confirmarEdicionInline(false);
  assert.equal(clase.nombre, 'FacturaVenta');

  // Agregar atributo inline estilo StarUML con tipo abreviado y PK
  e.agregarInlineRapido('atributo', clase);
  e.edicionInline.valor = '+ codigo factura: uuid PK';
  e.confirmarEdicionInline(false);
  assert.equal(clase.atributos.length, 1);
  assert.equal(clase.atributos[0].visibilidad, '+');
  assert.equal(clase.atributos[0].nombre, 'codigoFactura');
  assert.equal(clase.atributos[0].tipo, 'UUID');
  assert.equal(clase.atributos[0].es_clave_primaria, true);

  // Agregar método inline con parámetros y retorno abreviado
  e.agregarInlineRapido('metodo', clase);
  e.edicionInline.valor = '+ calcularTotal(tasa: double, notas: str): dec';
  e.confirmarEdicionInline(false);
  assert.equal(clase.metodos.length, 1);
  assert.equal(clase.metodos[0].nombre, 'calcularTotal');
  assert.equal(clase.metodos[0].tipo_retorno, 'BigDecimal');
  assert.deepEqual(copia(clase.metodos[0].parametros.map((p) => [p.nombre, p.tipo])), [['tasa', 'Double'], ['notas', 'String']]);

  // Atajos de cursor H (mano) y V (seleccionar)
  e.teclaLienzo({ key: 'h', target: { tagName: 'BODY' } });
  assert.equal(e.herramienta, 'mano');
  e.teclaLienzo({ key: 'v', target: { tagName: 'BODY' } });
  assert.equal(e.herramienta, 'seleccionar');
});

test('presencia, cursores y bloqueos conservan color por colaborador y limpian desconectados', () => {
  const e = editor();
  const cid = e.modelo.clases[0].id;
  e.usuarioActual = { id: 'u-yo', nombre: 'Yo' };
  e.procesarEventoWs({
    tipo: 'PRESENCIA',
    conectados: [
      { usuario_id: 'u-yo', nombre: 'Yo', rol: 'propietario', color: '#2563EB' },
      { usuario_id: 'u-ana', nombre: 'Ana', rol: 'editor', color: '#DB2777' },
      { usuario_id: 'u-carlos', nombre: 'Carlos', rol: 'lector', color: '#D97706' },
    ],
    bloqueos: {
      [cid]: { elemento_id: cid, usuario_id: 'u-ana', nombre: 'Ana', color: '#DB2777' },
    },
  });

  // Bloqueo de otro devuelve color exacto del colaborador y actividad en lista
  const bloq = e.bloqueoDeOtro(cid);
  assert.equal(bloq.nombre, 'Ana');
  assert.equal(bloq.color, '#DB2777');
  assert.match(e.bloqueoActivoDeUsuario('u-ana'), /Editando/);

  // Cursor remoto guarda color único del colaborador y nunca el propio
  e.procesarEventoWs({ tipo: 'CURSOR', usuario_id: 'u-yo', nombre: 'Yo', color: '#2563EB', x: 10, y: 10 });
  e.procesarEventoWs({ tipo: 'CURSOR', usuario_id: 'u-ana', nombre: 'Ana', color: '#DB2777', x: 240, y: 180 });
  e.procesarEventoWs({ tipo: 'CURSOR', usuario_id: 'u-carlos', nombre: 'Carlos', x: 500, y: 120 });
  assert.equal(e.cursoresRemotos['u-yo'], undefined);
  assert.equal(e.cursoresRemotos['u-ana'].color, '#DB2777');
  assert.equal(e.cursoresRemotos['u-carlos'].color, '#D97706');

  // Cuando Carlos sale de PRESENCIA, su cursor remoto se elimina automáticamente
  e.procesarEventoWs({
    tipo: 'PRESENCIA',
    conectados: [
      { usuario_id: 'u-yo', nombre: 'Yo', rol: 'propietario', color: '#2563EB' },
      { usuario_id: 'u-ana', nombre: 'Ana', rol: 'editor', color: '#DB2777' },
    ],
  });
  assert.equal(e.cursoresRemotos['u-carlos'], undefined);
  assert.ok(e.cursoresRemotos['u-ana']);
});
