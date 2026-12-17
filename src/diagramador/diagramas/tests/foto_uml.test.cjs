const assert = require('node:assert/strict');
const {test} = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function prepararContexto() {
  let giro = null;
  const ctx = { fillRect() {}, translate() {}, rotate(v) { giro = v; }, drawImage() {} };
  const canvas = { getContext: () => ctx, toBlob: cb => cb(new Blob(['jpg'], {type:'image/jpeg'})) };
  const window = {};
  class Foto { constructor() { this.naturalWidth = 1000; this.naturalHeight = 1500; } set src(_) { this.onload(); } }
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../static/diagramas/js/foto_uml.js'), 'utf8'),
    {window, URL: {createObjectURL: () => 'blob:original', revokeObjectURL: () => {}}, Image: Foto,
      document: {createElement: () => canvas}, File, Blob});
  return {window, ctx, canvas, getGiro: () => giro};
}

test('sin ajustes conserva exactamente el archivo original', async () => {
  const {window} = prepararContexto(); const foto = new File(['foto'], 'original.jpg', {type:'image/jpeg'});
  assert.equal(await window.prepararFotoUml(foto, 0, false), foto);
});

test('giro y contraste opcionales producen una copia sin modificar original', async () => {
  const {window, ctx, canvas, getGiro} = prepararContexto(); const foto = new File(['foto'], 'original.jpg', {type:'image/jpeg'});
  const copia = await window.prepararFotoUml(foto, 90, true);
  assert.notEqual(copia, foto); assert.equal(canvas.width, 1500); assert.equal(canvas.height, 1000);
  assert.equal(getGiro(), Math.PI / 2); assert.match(ctx.filter, /grayscale/);
  assert.equal(await foto.text(), 'foto');
});
