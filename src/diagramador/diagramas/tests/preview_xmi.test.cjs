const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {test} = require('node:test');

function crearEditor(fetch) {
  let factory;
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../static/diagramas/lienzo/editor_uml.js'), 'utf8'), {
    document: {addEventListener: (_, cb) => cb()},
    Alpine: {data: (_, f) => {factory = f;}},
    fetch,
  });
  const e = factory();
  e.$el = {dataset: {}}; // toolbar scope has no root dataset
  e.rutasApi = {urlXmiPreview: '/xmi/diagramas/id/preview/'};
  return e;
}
const json = (data, status = 200) => ({
  ok: status === 200, status,
  headers: {get: () => 'application/json'},
  json: async () => data,
});

test('XMI preview uses root URL even from nested toolbar', async () => {
  let url;
  const e = crearEditor(async (u) => {url = u; return json({xmi: '<XMI/>'});});
  await e.abrirPreviewXmi();
  assert.equal(url, '/xmi/diagramas/id/preview/');
  assert.equal(e.previewXmi, '<XMI/>');
  assert.equal(e.xmiListo, true);
});

test('XMI preview first saves pending edits and blocks stale export', async () => {
  let fetched = 0;
  const e = crearEditor(async () => {fetched++; return json({xmi: '<XMI/>'});});
  e.cambiosSinGuardar = true;
  e.persistirLienzo = async () => {};
  await e.abrirPreviewXmi();
  assert.equal(fetched, 0);
  assert.equal(e.xmiListo, false);
  assert.match(e.previewXmi, /Guarda los cambios/);
  e.persistirLienzo = async () => {e.cambiosSinGuardar = false;};
  await e.abrirPreviewXmi();
  assert.equal(fetched, 1);
  assert.equal(e.xmiListo, true);
});

test('XMI errors cannot be offered as a valid download', async () => {
  const e = crearEditor(async () => json({mensaje: 'Modelo no exportable'}, 422));
  e.xmiListo = true;
  await e.abrirPreviewXmi();
  assert.equal(e.previewXmi, 'Modelo no exportable');
  assert.equal(e.xmiListo, false);
});
