// Fuente completa del componente Alpine 'editorUML' para las pruebas con Node:
// primero el estado del asistente (asistente_ia) y luego el editor del lienzo (diagramas).
const fs = require('node:fs');
const path = require('node:path');

module.exports = function fuenteEditor() {
  const asistente = path.join(__dirname, '../../asistente_ia/static/asistente_ia/js/asistente_editor.js');
  const editor = path.join(__dirname, '../static/diagramas/lienzo/editor_uml.js');
  return fs.readFileSync(asistente, 'utf8') + '\n' + fs.readFileSync(editor, 'utf8');
};
