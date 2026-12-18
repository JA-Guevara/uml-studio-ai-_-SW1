const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {test} = require('node:test');

function crearEditor(fetch) {
  let factory;
  vm.runInNewContext(require('./fuente_editor.cjs')(), {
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

test('XMI preview switches between XMI 1.1 and XMI 2.1 with matching download URL', async () => {
  const urls = [];
  const e = crearEditor(async (u) => {
    urls.push(u);
    return json({xmi: u.includes('formato=2.1') ? '<xmi:XMI xmi:version="2.1"/>' : '<XMI xmi.version="1.1"/>'});
  });
  e.rutasApi.urlXmiDescargar = '/xmi/diagramas/id/';
  await e.abrirPreviewXmi('1.1');
  assert.equal(e.urlDescargaXmiActiva(), '/xmi/diagramas/id/');
  await e.cambiarTabXmi('xmi21');
  assert.equal(e.urlDescargaXmiActiva(), '/xmi/diagramas/id/?formato=2.1');
  assert.match(e.contenidoPreviewXmi(), /2\.1/);
  assert.deepEqual(urls, ['/xmi/diagramas/id/preview/', '/xmi/diagramas/id/preview/?formato=2.1']);
});
