const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {test} = require('node:test');

const fuente = fs.readFileSync(path.join(__dirname,'../static/diagramas/lienzo/editor_uml.js'),'utf8');
function setup(fetch = async () => {throw new Error("unexpected fetch");}) {
  let factory, objetivo = null;
  const avisos = [], guardados = [], locks = [];
  const document = {addEventListener: (_, cb) => cb(), elementFromPoint: () => objetivo};
  vm.runInNewContext(fuente, {
    fetch, document, Alpine: {data: (_,f) => factory = f},
    window: {mostrarToast: (...a) => avisos.push(a), pedirConfirmacion: async () => true},
    WebSocket: {OPEN:1}, clearTimeout: () => {}, setTimeout: () => 1,
  });
  const e = factory();
  const cls = (id,x,y) => ({id,nombre:id,tipo_elemento:'clase',x,y,ancho:230,alto:140,atributos:[],metodos:[],valores_enum:[]});
  e.modelo = {esquema_version:2, clases:[cls('A',20,20),cls('B',320,80),cls('C',620,200)],
    relaciones:[{id:'r',tipo:'asociacion',origen_id:'A',destino_id:'B',etiqueta:'compra'}],
    notas:[{id:'n',texto:'Nota',x:100,y:380,ancho:210,alto:90,conectada_a_id:'A'}],metadatos:{}};
  e.modeloBase = e._copiar(e.modelo);
  e.puedeEditar = true; e.usuarioActual.id = 'yo'; e.panX = e.panY = 0; e.ajusteCuadricula = false;
  e.$refs = {svgLienzo: {}, zonaLienzo:{getBoundingClientRect: () => ({left:0,top:0,width:1000,height:700}),contains:()=>true}};
  e.programarGuardado = (...a) => guardados.push(a);
  e.enviarWs = a => locks.push(a);
  return {e,document,avisos,guardados,locks,setObjetivo: id => {objetivo = id ? {closest:()=>({getAttribute:()=>id})} : null;}};
}
const ev = (x,y,extra={}) => ({clientX:x,clientY:y,button:0,pointerId:1,target:{},...extra});
const copia = x => JSON.parse(JSON.stringify(x));

test('click solo selecciona, no crea historial ni modifica coordenadas', () => {
  const {e,guardados} = setup(), c=e.modelo.clases[0];
  e.iniciarArrastreClase(ev(30,30),c);
  e.soltarPuntero(ev(32,31));
  assert.equal(e.seleccionadoId,'A');
  assert.equal(c.x,20); assert.equal(c.y,20);
  assert.equal(e.historialAtras.length,0);
  assert.equal(guardados.length,0);
  assert.equal(e.punteroActivo,null);
});

test('arrastre mueve conectores en vista previa y guarda una vez al soltar', () => {
  const {e,guardados} = setup(), c=e.modelo.clases[0], r=e.modelo.relaciones[0];
  const antes=e.geomRel(r).path;
  e.iniciarArrastreClase(ev(30,30),c);
  e.moverPuntero(ev(80,90));
  assert.equal(c.x,20);
  assert.equal(e.posicionVisual(c).x,70);
  assert.notEqual(e.geomRel(r).path,antes);
  assert.equal(guardados.length,0);
  e.soltarPuntero(ev(80,90));
  assert.equal(c.x,70); assert.equal(c.y,80);
  assert.equal(e.historialAtras.length,1); assert.equal(guardados.length,1);
  e.moverPuntero(ev(200,200));
  assert.equal(c.x,70);
  e.deshacer(); assert.equal(e.modelo.clases[0].x,20);
  e.rehacer(); assert.equal(e.modelo.clases[0].x,70);
});

test('escape y cancelación del puntero descartan el borrador sin tocar modelo', () => {
  const {e,guardados} = setup(), c=e.modelo.clases[0];
  e.iniciarArrastreClase(ev(30,30),c); e.moverPuntero(ev(120,120));
  e.teclaLienzo({key:'Escape',target:{tagName:'BODY'}});
  assert.equal(e.posicionVisual(c).x,20);
  e.soltarPuntero(ev(120,120));
  assert.equal(guardados.length,0);
  assert.equal(e.historialAtras.length,0);
});

test('dos clases seleccionadas se mueven juntas sin alterar distancia ni pisar bloqueos', () => {
  const {e,guardados} = setup();
  e.seleccionarElemento('clase','A');
  e.iniciarArrastreClase(ev(330,90,{shiftKey:true}),e.modelo.clases[1]);
  assert.equal(e.tipoSeleccion,'grupo');
  e.iniciarArrastreClase(ev(30,30),e.modelo.clases[0]); e.moverPuntero(ev(78,90)); e.soltarPuntero(ev(78,90));
  assert.equal(e.modelo.clases[0].x,68); assert.equal(e.modelo.clases[1].x,368);
  assert.equal(guardados.length,1);
  e.bloqueos.B={usuario_id:'otro'};
  e.iniciarArrastreClase(ev(80,90),e.modelo.clases[0]); e.soltarPuntero(ev(140,130));
  assert.equal(guardados.length,1); assert.equal(e.modelo.clases[0].x,68);
});

test('marco elige clases completas; un clic en blanco libera selección', () => {
  const {e,locks} = setup();
  e.iniciarPan(ev(0,0,{target:e.$refs.svgLienzo}));
  e.moverPuntero(ev(570,300)); e.soltarPuntero(ev(570,300));
  assert.deepEqual(copia(e.seleccionMultiple.map(x=>x.id)),['A','B']);
  assert.equal(locks.filter(x=>x.tipo==='LOCK_ELEMENT').length,2);
  e.iniciarPan(ev(900,600,{target:e.$refs.svgLienzo})); e.soltarPuntero(ev(900,600));
  assert.equal(e.seleccionMultiple.length,0);
  assert.equal(locks.filter(x=>x.tipo==='UNLOCK_ELEMENT').length,2);
});

test('movimiento remoto durante borrador no resucita ni sobrescribe un elemento', () => {
  const {e,guardados,avisos} = setup(), c=e.modelo.clases[0];
  e.iniciarArrastreClase(ev(30,30),c); e.moverPuntero(ev(70,50));
  const remoto=e._copiar(e.modelo); remoto.clases[0].x=220;
  e.fusionarModeloRemoto(remoto,2);
  e.soltarPuntero(ev(70,50));
  assert.equal(e.modelo.clases[0].x,220);
  assert.equal(guardados.length,0);
  assert.ok(avisos.length);
});

test('arrastrar puerto agrega relación; click de puerto no genera autoasociación', () => {
  const {e,setObjetivo,guardados} = setup(), c=e.modelo.clases[0];
  e.iniciarConexionPuerto(ev(250,70),c,{x:230,y:50});
  setObjetivo('A'); e.soltarPuntero(ev(250,70));
  assert.equal(e.modelo.relaciones.length,1);
  e.iniciarConexionPuerto(ev(250,70),c,{x:230,y:50});
  e.moverPuntero(ev(650,200)); setObjetivo('C'); e.soltarPuntero(ev(650,200));
  assert.equal(e.modelo.relaciones.length,2);
  assert.equal(e.modelo.relaciones[1].destino_id,'C');
  assert.equal(guardados.length,1);
});

test('reconexión conserva identidad, etiqueta, no duplica y se puede deshacer', () => {
  const {e,setObjetivo,guardados} = setup(), r=e.modelo.relaciones[0];
  e.seleccionarElemento('relacion',r.id);
  e.iniciarReconexion(ev(320,150),r,'destino_id');
  e.moverPuntero(ev(650,220)); setObjetivo('C'); e.soltarPuntero(ev(650,220));
  assert.equal(e.modelo.relaciones.length,1);
  assert.equal(r.id,'r'); assert.equal(r.etiqueta,'compra'); assert.equal(r.destino_id,'C');
  assert.equal(guardados.length,1);
  e.deshacer(); assert.equal(e.modelo.relaciones[0].destino_id,'B');
});

test('resize provisional conserva ancho hasta confirmar; no-op no usa historial', () => {
  const {e,guardados}=setup(), c=e.modelo.clases[0];
  e.iniciarRedimensionClase(ev(250,100),c); e.soltarPuntero(ev(251,100));
  assert.equal(e.historialAtras.length,0);
  e.iniciarRedimensionClase(ev(250,100),c); e.moverPuntero(ev(320,100));
  assert.equal(c.ancho,230); assert.equal(e.anchoVisual(c),300);
  e.soltarPuntero(ev(320,100));
  assert.equal(c.ancho,300); assert.equal(guardados.length,1);
});

test('zoom mantiene anclaje del cursor y permite ajustar un modelo con solo notas', () => {
  const {e}=setup(); e.panX=50; e.panY=80;
  const p=e._coordsLienzo(ev(400,250)); e.hacerZoomRueda({...ev(400,250),deltaY:-1});
  const despues=e._coordsLienzo(ev(400,250));
  assert.ok(Math.abs(p.x-despues.x)<1e-9); assert.ok(Math.abs(p.y-despues.y)<1e-9);
  e.modelo.clases=[]; e.modelo.relaciones=[]; e.modelo.notas[0].x=-500; e.ajustarVista();
  assert.ok(e.panX>500);
});

test('lectura, atajos dentro de formularios y bloqueo durante gesto no modifican modelo', () => {
  const {e,guardados}=setup(); e.puedeEditar=false;
  e.iniciarArrastreClase(ev(30,30),e.modelo.clases[0]); e.soltarPuntero(ev(100,100));
  assert.equal(e.modelo.clases[0].x,20);
  e.puedeEditar=true;
  let prevenido=false;
  e.teclaLienzo({key:'a',ctrlKey:true,target:{tagName:'INPUT'},preventDefault:()=>prevenido=true});
  assert.equal(prevenido,false);
  e.iniciarArrastreClase(ev(30,30),e.modelo.clases[0]); e.moverPuntero(ev(80,80));
  e.bloqueos.A={usuario_id:'otro'}; e.soltarPuntero(ev(80,80));
  assert.equal(e.modelo.clases[0].x,20); assert.equal(guardados.length,0);
});

test('borrar clase limpia relaciones y notas asociadas de forma atómica; undo las restaura', async () => {
  const {e,guardados}=setup(); e.seleccionarElemento('clase','A');
  await e.eliminarClaseActual();
  assert.equal(e.modelo.clases.length,2); assert.equal(e.modelo.relaciones.length,0);
  assert.equal(e.modelo.notas[0].conectada_a_id,null); assert.equal(e.seleccionMultiple.length,0);
  assert.equal(guardados.length,1);
  e.deshacer(); assert.equal(e.modelo.notas[0].conectada_a_id,'A'); assert.equal(e.modelo.relaciones.length,1);
});

test('nuevos clasificadores son vacíos, tienen nombres únicos y drop preserva coordenadas negativas', () => {
  const {e}=setup();
  e.agregarClase('interfaz'); e.agregarClase('interfaz');
  assert.equal(e.modelo.clases.at(-1).nombre,'IServicio2');
  assert.equal(e.modelo.clases.at(-1).atributos.length,0);
  e.panX=1000; e.panY=1000;
  e.soltarDesdePaleta({...ev(40,40),dataTransfer:{getData:()=>JSON.stringify({categoria:'clase',valor:'clase'})}});
  assert.ok(e.modelo.clases.at(-1).x<0);
});

test('markup conecta pointerup global, sin detenerlo en clase, y usa puntos de reconexión', () => {
  const html=fs.readFileSync(path.join(__dirname,'../templates/diagramas/lienzo.html'),'utf8');
  assert.match(html, /@pointerup\.window="soltarPuntero\(\$event\)"/);
  assert.doesNotMatch(html,/@mouseup\.stop="soltarEnClase/);
  assert.match(html, /iniciarReconexion\(\$event/);
  assert.match(html, /posicionVisual\(c\)/);
  assert.match(html, /:data-clase-id="c.id"/);
});

test('ACK normaliza campos del servidor mientras el usuario mueve o deshace la misma clase', () => {
  const {e}=setup();
  const enviado=e._copiar(e.modelo), local=e._copiar(enviado), ack=e._copiar(enviado);
  enviado.clases[0].metodos=[{id:'m',nombre:'buscar',parametros:[]}];
  local.clases[0].metodos=[{id:'m',nombre:'buscar',parametros:[]}];
  local.clases[0].x=120; // edit after PATCH sent
  ack.clases[0].metodos=[{id:'m',nombre:'buscar',parametros:[],es_estatico:false}];
  const resultado=e._fusionarConfirmacion(enviado,local,ack);
  assert.equal(resultado.clases[0].x,120);
  assert.equal(resultado.clases[0].metodos[0].es_estatico,false);
  local.clases[0].metodos=[];
  assert.equal(e._fusionarConfirmacion(enviado,local,ack).clases[0].metodos.length,0);
});

test('broadcast anterior al ACK no dispara conflicto falso ni limpia historial', async () => {
  let resolver;
  const {e}=setup(() => new Promise(r=>resolver=r));
  e.csrf=()=>''; e.rutasApi.urlModelo='/modelo/';
  e._registrarHistorial();
  e.modelo.clases[0].x=100;
  const ack=e._copiar(e.modelo);
  const promesa=e.persistirLienzo('arrastre');
  assert.equal(e.guardandoEnCurso,true);
  e.modelo.clases[0].x=20; // deshizo mientras request en vuelo
  e.procesarEventoWs({tipo:'DIAGRAMA_ACTUALIZADO',usuario_id:'yo',revision:2,modelo:ack});
  assert.equal(e.revision,1);
  resolver({ok:true,status:200,json:async()=>({revision:2,modelo:ack,validacion:{}})});
  await promesa;
  assert.equal(e.revision,2);
  assert.equal(e.modelo.clases[0].x,20);
  assert.equal(e.modeloBase.clases[0].x,100);
  assert.equal(e.conflictosEdicion.length,0);
  assert.equal(e.historialAtras.length,1);
  assert.equal(e.eventosPendientesWs.length,0);
});

test('broadcast posterior real se conserva y fusiona después del ACK', async () => {
  let resolver;
  const {e}=setup(() => new Promise(r=>resolver=r));
  e.csrf=()=>''; e.rutasApi.urlModelo='/modelo/';
  e.modelo.clases[0].x=100; const ack=e._copiar(e.modelo);
  const promesa=e.persistirLienzo('arrastre');
  const remoto=e._copiar(ack); remoto.clases[1].nombre='B remoto';
  e.procesarEventoWs({tipo:'DIAGRAMA_ACTUALIZADO',usuario_id:'otro',revision:3,modelo:remoto});
  resolver({ok:true,status:200,json:async()=>({revision:2,modelo:ack,validacion:{}})});
  await promesa;
  assert.equal(e.revision,3);
  assert.equal(e.modelo.clases[1].nombre,'B remoto');
  assert.equal(e.modelo.clases[0].x,100);
  assert.equal(e.conflictosEdicion.length,0);
});
