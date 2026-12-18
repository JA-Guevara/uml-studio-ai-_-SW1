const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {test} = require('node:test');

let factory;
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../static/diagramas/lienzo/edicion_directa.js'), 'utf8'), {
  document: {addEventListener: (_, cb) => cb()},
  Alpine: {data: (_, f) => {factory = f;}},
});

function editor() {
  const e = factory();
  e.modelo = {clases: [{id: 'c1', nombre: 'Cliente', tipo_elemento: 'clase', atributos: [], metodos: [], valores_enum: []}]};
  e.puedeEditarElemento = () => true;
  e.seleccionarElemento = () => {};
  e.$nextTick = () => {};
  e._igual = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  e._registrarHistorial = () => {e.historial = (e.historial || 0) + 1;};
  e.programarGuardado = () => {e.guardados = (e.guardados || 0) + 1;};
  return e;
}

test('editar directamente conserva modelo original hasta guardar e incluye parámetros', () => {
  const e = editor(); e.abrirClaseDirecta('c1');
  e.claseDirecta.nombre = 'Comprador'; e.nuevoAtributoDirecto(); e.nuevoMetodoDirecto();
  e.nuevoParametroDirecto(e.claseDirecta.metodos[0]);
  assert.equal(e.modelo.clases[0].nombre, 'Cliente');
  e.guardarClaseDirecta();
  assert.equal(e.errorClaseDirecta, ''); assert.equal(e.modelo.clases[0].nombre, 'Comprador');
  assert.equal(e.modelo.clases[0].metodos[0].parametros.length, 1);
  assert.equal(e.historial, 1); assert.equal(e.guardados, 1);
});

test('cancelar y conflicto remoto no pisan el modelo', () => {
  const e = editor(); e.abrirClaseDirecta('c1'); e.claseDirecta.nombre = 'Local'; e.cerrarClaseDirecta();
  assert.equal(e.modelo.clases[0].nombre, 'Cliente');
  e.abrirClaseDirecta('c1'); e.claseDirecta.nombre = 'Local'; e.modelo.clases[0].nombre = 'Remoto';
  e.guardarClaseDirecta(); assert.ok(e.errorClaseDirecta); assert.equal(e.modelo.clases[0].nombre, 'Remoto');
  assert.equal(e.guardados, undefined);
});

test('impide nombres duplicados y firmas repetidas', () => {
  const e = editor(); e.abrirClaseDirecta('c1'); e.nuevoAtributoDirecto(); e.nuevoAtributoDirecto();
  e.claseDirecta.atributos[1].nombre = e.claseDirecta.atributos[0].nombre;
  e.guardarClaseDirecta(); assert.match(e.errorClaseDirecta, /mismo nombre/); assert.equal(e.modelo.clases[0].atributos.length, 0);
});

test('editar relación y nota desde modales contextuales tipo EA', () => {
  const e = editor();
  e.puedeEditar = true;
  e.modelo.clases.push({ id: 'c2', nombre: 'Pedido', tipo_elemento: 'clase', atributos: [], metodos: [], valores_enum: [] });
  e.modelo.relaciones = [{ id: 'r1', origen_id: 'c1', destino_id: 'c2', tipo: 'asociacion', etiqueta: '', multiplicidad_origen: '1', multiplicidad_destino: '0..*', rol_origen: 'a', rol_destino: 'b' }];
  e.modelo.notas = [{ id: 'n1', texto: 'Inicial' }];

  e.abrirRelacionDirecta('r1');
  e.relacionDirecta.tipo = 'composicion';
  e.invertirRelacionDirecta();
  e.guardarRelacionDirecta();
  assert.equal(e.modelo.relaciones[0].tipo, 'composicion');
  assert.equal(e.modelo.relaciones[0].origen_id, 'c2');
  assert.equal(e.modelo.relaciones[0].multiplicidad_origen, '0..*');

  e.abrirNotaDirecta('n1');
  e.notaDirecta.texto = 'Nota actualizada';
  e.guardarNotaDirecta();
  assert.equal(e.modelo.notas[0].texto, 'Nota actualizada');
});

test('auto-corrección de nombres con espacios/tildes y catálogo de tipos ampliado', () => {
  const e = editor();
  e.modelo.clases[0].atributos = [
    { id: 'a1', nombre: 'Monto total', tipo: 'BigDecimal', visibilidad: '-', es_clave_primaria: false, es_estatico: false, requerido: true },
    { id: 'a2', nombre: 'Teléfono', tipo: 'String', visibilidad: '-', es_clave_primaria: false, es_estatico: false, requerido: false },
  ];
  e.abrirClaseDirecta('c1', 'atributos');
  assert.equal(e.mostrarOpcionesAvanzadasAtr, false);
  assert.equal(e.hayNombresCorregibles(), true);
  e.guardarClaseDirecta();
  assert.match(e.errorClaseDirecta, /Monto total/);
  e.corregirNombresClaseDirecta();
  assert.equal(e.errorClaseDirecta, '');
  assert.equal(e.claseDirecta.atributos[0].nombre, 'montoTotal');
  assert.equal(e.claseDirecta.atributos[1].nombre, 'telefono');
  assert.equal(e.esTipoCatalogo('LocalTime', false), true);
  assert.equal(e.esTipoCatalogo('Cliente', false), true);
  e.guardarClaseDirecta();
  assert.equal(e.modelo.clases[0].atributos[0].nombre, 'montoTotal');
});
