"""Pruebas del contrato entre el modelo UML, Spring Boot y Flutter."""
import json
import os
import shutil
import socket
import subprocess
import time
from xml.etree import ElementTree
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pytest

from diagramador.generacion.domain.plan_generacion import construir_plan_generacion
from diagramador.generacion.infrastructure.renderizador import renderizar_backend_springboot, renderizar_movil_flutter


def _modelo_simple():
    return {
        "clases": [{
            "id": "cliente", "nombre": "Cliente", "tipo_elemento": "clase",
            "atributos": [
                {"nombre": "id", "tipo": "UUID", "es_clave_primaria": True},
                {"nombre": "nombre", "tipo": "String", "es_nulo": False},
            ],
        }],
        "relaciones": [],
    }


def _plan():
    return construir_plan_generacion(_modelo_simple(), titulo="Prueba", slug="prueba")


def test_renderiza_sync_sin_case_duplicado_y_con_validacion():
    archivos = {a.ruta: a.contenido for a in renderizar_backend_springboot(_plan())}
    sync = next(v for k, v in archivos.items() if k.endswith("SyncController.java"))
    servicio = next(v for k, v in archivos.items() if k.endswith("ClienteService.java"))
    assert sync.count('case "cliente":') == 1
    assert 'Service.sincronizarUpsert(syncId, operacion, payload, mapper)' in sync
    assert 'res.put("queueId", queueId)' in sync
    assert "validator.validate(dto)" in servicio
    assert "repository.saveAndFlush(entidad)" in servicio


def test_renderiza_cola_persistente_y_reconoce_cada_operacion():
    archivos = {a.ruta: a.contenido for a in renderizar_movil_flutter(_plan())}
    local = archivos["lib/services/local_store.dart"]
    sync = archivos["lib/services/sync_service.dart"]
    assert "Future<void> actualizarLocal" in local
    assert "db.transaction" in local
    assert "marcarSincronizados(Set<int> queueIds)" in local
    assert "r['queueId'] == op.queueId" in sync
    assert "marcarSincronizados({op.queueId})" in sync


def test_nombre_movil_escapa_literales_dart_y_xml():
    nombre = "Cliente's & $ventas"
    plan = construir_plan_generacion(_modelo_simple(), titulo="Ventas: prueba", slug="ventas", tema_raw={"nombre_app": nombre})
    archivos = {a.ruta: a.contenido for a in renderizar_movil_flutter(plan)}
    manifest = next(v for k, v in archivos.items() if k.endswith("AndroidManifest.xml"))
    aplicacion = ElementTree.fromstring(manifest).find("application")
    assert aplicacion.attrib["{http://schemas.android.com/apk/res/android}label"] == nombre
    assert r"\$ventas" in archivos["lib/main.dart"]
    assert 'description: "' in archivos["pubspec.yaml"]


def test_voz_no_selecciona_primer_registro_para_eliminar_o_actualizar():
    archivos = {a.ruta: a.contenido for a in renderizar_movil_flutter(_plan())}
    pantalla = archivos["lib/screens/home_screen.dart"]
    voz = archivos["lib/services/voice_command_service.dart"]
    assert "_elegirRegistroVoz(meta)" in pantalla
    assert "_confirmarEliminar(meta, lista.first)" not in pantalla
    assert "editar ? 'actualizar' : 'crear'" in voz


def test_reglas_negocio_metodo_compilan_a_validaciones_java_reales():
    modelo = {
        "clases": [
            {
                "id": "e1", "nombre": "EstadoPedido", "tipo_elemento": "enumeracion",
                "valores_enum": ["BORRADOR", "CONFIRMADO"],
            },
            {
                "id": "c1", "nombre": "Pedido", "tipo_elemento": "clase",
                "atributos": [
                    {"nombre": "id", "tipo": "UUID", "es_clave_primaria": True},
                    {"nombre": "estado", "tipo": "EstadoPedido", "es_nulo": False},
                ],
                "metodos": [{
                    "nombre": "confirmarPedido",
                    "tipo_retorno": "Boolean",
                    "parametros": [{"nombre": "motivo", "tipo": "String"}],
                    "especificacion": {
                        "descripcion_funcional": "Confirma el pedido.",
                        "precondiciones": ["El pedido tiene ítems"],
                        "postcondiciones": ["estado = CONFIRMADO"],
                        "reglas_negocio": [
                            {"tipo": "state_transition", "campos": ["estado"],
                             "descripcion": "Solo pedidos en borrador pueden confirmarse."},
                            {"tipo": "length", "campos": ["motivo"], "minimo": 3, "maximo": 100,
                             "descripcion": "El motivo debe tener al menos 3 caracteres."},
                        ],
                    },
                }],
            },
        ],
        "relaciones": [],
    }
    plan = construir_plan_generacion(modelo, titulo="Ventas", slug="ventas")
    archivos = {a.ruta: a.contenido for a in renderizar_backend_springboot(plan)}
    servicio = next(v for k, v in archivos.items() if k.endswith("PedidoService.java"))
    assert "import com.diagramador.ventas.model.EstadoPedido;" in servicio
    assert "if (entidad.getEstado() != EstadoPedido.BORRADOR)" in servicio
    assert "entidad.setEstado(EstadoPedido.CONFIRMADO);" in servicio
    assert 'txtRegla2.length() < 3' in servicio
    assert "// Precondición declarada en UML: El pedido tiene ítems" in servicio


def test_backend_generado_incluye_env_postgres_redis_y_scripts_arranque():
    plan = _plan()
    archivos = {a.ruta: a.contenido for a in renderizar_backend_springboot(plan)}
    assert ".env.example" in archivos
    assert "DATABASE_URL" in archivos[".env.example"]
    assert "OLLAMA_URL" in archivos[".env.example"]
    assert "REDIS_URL" in archivos[".env.example"]
    assert "SPRING_DATASOURCE_URL" in archivos[".env.example"]
    assert "REDIS_HOST" in archivos[".env.example"]
    app_java = next(v for k, v in archivos.items() if k.endswith("/Application.java"))
    assert "aplicarUrlsDeEntorno" in app_java and "jdbc:postgresql://" in app_java
    asistente_java = next(v for k, v in archivos.items() if k.endswith("/AsistenteController.java"))
    assert '/api/asistente' in asistente_java and '/api/chat' in asistente_java
    assert plan.opciones.nombre_artefacto == "prueba"
    assert plan.opciones.nombre_paquete_flutter == "prueba"
    assert plan.opciones.paquete_java == "com.diagramador.prueba"
    assert "ejecutar.ps1" in archivos and "spring-boot:run" in archivos["ejecutar.ps1"]
    assert "apache-maven" in archivos["ejecutar.ps1"] and "-Offline" in archivos["ejecutar.ps1"]
    assert "ejecutar.sh" in archivos and "mvn spring-boot:run" in archivos["ejecutar.sh"]
    assert "redis:" in archivos["docker-compose.yml"]

    movil = {a.ruta: a.contenido for a in renderizar_movil_flutter(plan)}
    assert "name: prueba" in movil["pubspec.yaml"]
    assert ".env.example" in movil and "API_BASE_URL" in movil[".env.example"]
    assert "ejecutar.ps1" in movil and "adb reverse" in movil["ejecutar.ps1"]
    assert "interpretarConAsistente" in movil["lib/services/sync_service.dart"]
    assert "relacionesFk" in movil["lib/screens/home_screen.dart"]
    assert "DropdownButtonFormField" in movil["lib/screens/home_screen.dart"]


def test_normaliza_siglas_mayusculas_y_tildes_sin_colision_jackson():
    modelo = {
        "clases": [
            {
                "id": "cli",
                "nombre": "Cliente",
                "tipo_elemento": "clase",
                "atributos": [
                    {"nombre": "CI", "tipo": "String", "es_nulo": False},
                    {"nombre": "Nombre", "tipo": "String", "es_nulo": False},
                    {"nombre": "Teléfono", "tipo": "String", "es_nulo": False},
                ],
            },
            {
                "id": "trx",
                "nombre": "Transacción",
                "tipo_elemento": "clase",
                "atributos": [
                    {"nombre": "ID", "tipo": "UUID", "es_clave_primaria": False, "es_nulo": False},
                    {"nombre": "Fecha_Ven", "tipo": "LocalDate", "es_nulo": False},
                    {"nombre": "Monto total", "tipo": "BigDecimal", "es_nulo": False},
                ],
            },
        ],
        "relaciones": [],
    }
    plan = construir_plan_generacion(modelo, titulo="Sistema Ventas", slug="a3eo69eq7w")
    assert plan.opciones.nombre_artefacto == "sistema-ventas"
    assert plan.opciones.paquete_java == "com.diagramador.sistema_ventas"
    assert plan.opciones.nombre_paquete_flutter == "sistema_ventas"

    archivos = {a.ruta: a.contenido for a in renderizar_backend_springboot(plan)}
    cliente_java = next(v for k, v in archivos.items() if k.endswith("/model/Cliente.java"))
    assert 'name = "ci"' in cliente_java and "private String ci;" in cliente_java
    assert 'name = "telefono"' in cliente_java and "private String telefono;" in cliente_java
    assert "telfono" not in cliente_java and 'name = "c_i"' not in cliente_java

    trx_java = next(v for k, v in archivos.items() if k.endswith("/model/Transaccion.java"))
    trx_dto = next(v for k, v in archivos.items() if k.endswith("/dto/TransaccionDto.java"))
    assert "@Id" in trx_java and "private UUID id;" in trx_java
    assert "private UUID iD;" not in trx_java and "getID()" not in trx_dto
    assert trx_dto.count("getId()") == 1
    assert "private LocalDate fechaVen;" in trx_dto
    assert "private BigDecimal montoTotal;" in trx_dto


def test_opciones_servicio_usan_titulo_en_vez_de_slug_aleatorio():
    from diagramador.generacion.features.generar_backend.services import _construir_opciones

    opts = _construir_opciones("Tienda de Electrodomésticos", "a3eo69eq7w")
    assert opts.nombre_artefacto == "tienda-de-electrodomesticos"
    assert opts.paquete_java == "com.diagramador.tienda_de_electrodomesticos"
    assert opts.nombre_paquete_flutter == "tienda_de_electrodomesticos"


@pytest.mark.skipif(os.environ.get("RUN_GENERATED_FLUTTER") != "1",
                    reason="Integración Flutter optativa: RUN_GENERATED_FLUTTER=1")
def test_flutter_generado_compila_y_prueba(tmp_path):
    flutter = shutil.which("flutter")
    assert flutter, "Flutter no está disponible en PATH"
    plan = _plan()
    for archivo in renderizar_movil_flutter(plan):
        destino = tmp_path / archivo.ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(archivo.contenido, encoding="utf-8")
    subprocess.run([flutter, "create", "--platforms=android", "--no-pub", "--project-name",
                    plan.opciones.nombre_paquete_flutter, "."], cwd=tmp_path, check=True, timeout=180)
    manifest = tmp_path / "android/app/src/main/AndroidManifest.xml"
    assert "android.permission.RECORD_AUDIO" in manifest.read_text(encoding="utf-8")
    subprocess.run([flutter, "pub", "get"], cwd=tmp_path, check=True, timeout=300)
    subprocess.run([flutter, "analyze"], cwd=tmp_path, check=True, timeout=300)
    subprocess.run([flutter, "test"], cwd=tmp_path, check=True, timeout=300)
    if os.environ.get("RUN_GENERATED_APK") == "1":
        subprocess.run([flutter, "build", "apk", "--debug"], cwd=tmp_path, check=True, timeout=900)
        assert (tmp_path / "build/app/outputs/flutter-apk/app-debug.apk").is_file()


@pytest.mark.skipif(
    os.environ.get("RUN_GENERATED_INTEGRATION") != "1" or not shutil.which("mvn") or not shutil.which("java"),
    reason="Integración optativa: RUN_GENERATED_INTEGRATION=1, Maven y JDK 17 disponibles",
)
def test_backend_generado_persiste_sincronizacion_real(tmp_path):
    mvn = shutil.which("mvn")
    java = shutil.which("java")
    assert mvn and java
    for archivo in renderizar_backend_springboot(_plan()):
        destino = tmp_path / archivo.ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(archivo.contenido, encoding="utf-8")
    subprocess.run([mvn, "-q", "-DskipTests", "package"], cwd=tmp_path, check=True, timeout=300)
    jar = next(p for p in (tmp_path / "target").glob("*.jar") if not p.name.endswith("-sources.jar"))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    base = f"http://127.0.0.1:{puerto}"

    def api(ruta, datos=None):
        req = Request(base + ruta, data=None if datos is None else json.dumps(datos).encode(),
                      headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=5) as response:
            return json.load(response)

    with (tmp_path / "spring.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [java, "-jar", str(jar), f"--server.port={puerto}", "--server.address=127.0.0.1"],
            cwd=tmp_path, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(90):
                try:
                    if api("/api/sync/health")["ok"]:
                        break
                except (URLError, HTTPError, TimeoutError):
                    pass
                assert proc.poll() is None, "El backend terminó durante el arranque"
                time.sleep(1)
            else:
                pytest.fail("Spring Boot no respondió a /api/sync/health")

            op = {"queueId": 1, "entidad": "Cliente", "syncId": "prueba-offline-1",
                  "operacion": "CREATE", "payload": {"nombre": "Guardado offline"}}
            resultado = api("/api/sync", {"operaciones": [op]})["resultados"][0]
            assert resultado["estado"] == "SINCRONIZADO"
            assert resultado["queueId"] == 1
            id_servidor = resultado["id"]
            assert api("/api/clientes/" + id_servidor)["nombre"] == "Guardado offline"
            assert api("/api/sync", {"operaciones": [op]})["resultados"][0]["id"] == id_servidor
            op.update(queueId=2, operacion="UPDATE", payload={"nombre": "Editado offline"})
            assert api("/api/sync", {"operaciones": [op]})["resultados"][0]["estado"] == "SINCRONIZADO"
            assert api("/api/clientes/" + id_servidor)["nombre"] == "Editado offline"
            op.update(queueId=3, operacion="DELETE", payload={})
            assert api("/api/sync", {"operaciones": [op]})["resultados"][0]["estado"] == "ELIMINADO"
            with pytest.raises(HTTPError) as error:
                api("/api/clientes/" + id_servidor)
            assert error.value.code == 404
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
