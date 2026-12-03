"""Asistente automático del servicio técnico: contesta en el PC con el manual y el diagnóstico, sin herramientas;
al dueño solo le llega el reporte del caso (tema, tipo, resuelto, resumen), nunca la conversación."""
import json
import subprocess

from nexo import asistente, soporte


class SoporteFalso:
    def __init__(self):
        self.reportes = []

    def reportar(self, caso):
        self.reportes.append(caso)

    def licencia(self):
        return "active"


def _json(respuesta="Prueba a reiniciar NexoControl. ¿Qué ves ahora?", **kw):
    return json.dumps({"respuesta": respuesta, "tema": "voz", "tipo": "fallo", "resuelto": False,
                       "resumen": "No le oye el micrófono", "nuevo_caso": True, **kw}, ensure_ascii=False)


class Claude:
    def __init__(self, *resultados, error=False, fallo=None):
        self.llamadas, self.resultados, self.error, self.fallo = [], list(resultados) or [_json()], error, fallo

    def __call__(self, orden, **kw):
        self.llamadas.append((orden, kw))
        if self.fallo:
            raise self.fallo
        r = self.resultados.pop(0) if len(self.resultados) > 1 else self.resultados[0]
        salida = json.dumps({"type": "result", "result": r, "is_error": self.error})
        return subprocess.CompletedProcess(orden, 0, stdout=salida.encode(), stderr=b"")


CFG = {"claude": {"ejecutable": "claude", "modelo": "sonnet"}, "idioma": "es"}


def _asistente(tmp_path, claude):
    s = SoporteFalso()
    return asistente.Asistente(CFG, s, carpeta=tmp_path, ejecutar=claude, diagnosticar=lambda: "Versión: 1.0.0\nLicencia: active"), s


def test_sin_herramientas_y_con_el_manual():
    o = asistente.orden(CFG)
    assert o[o.index("--tools") + 1] == "" and o[o.index("--system-prompt-file") + 1] == str(asistente.GUIA)
    assert asistente.GUIA.is_file() and "bypassPermissions" not in o and "--no-session-persistence" in o


def test_contesta_en_el_pc_y_al_dueno_solo_le_llega_el_reporte(tmp_path):
    c = Claude()
    a, s = _asistente(tmp_path, c)
    a.escribir("No me oye, me llamo Ana y mi correo es ana@ejemplo.com")
    assert a.contestar().startswith("Prueba a reiniciar")
    assert [m["de"] for m in a.mensajes()] == ["cliente", "bot"] and a.pensando is False
    assert s.reportes == [{"caso": 1, "tema": "voz", "tipo": "fallo", "resuelto": False, "resumen": "No le oye el micrófono"}]
    assert "ana@" not in json.dumps(s.reportes)  # la conversación no sale del PC
    entrada = c.llamadas[0][1]["input"].decode()
    assert "Licencia: active" in entrada and "Cliente: No me oye" in entrada


def test_la_conversacion_se_guarda_en_el_pc(tmp_path):
    a, _ = _asistente(tmp_path, Claude())
    a.escribir("Hola")
    a.contestar()
    b, _ = _asistente(tmp_path, Claude())
    assert [m["texto"] for m in b.mensajes()][0] == "Hola" and b.estado["caso"] == 1


def test_el_mismo_caso_se_actualiza_y_uno_nuevo_suma(tmp_path):
    c = Claude(_json(), _json(respuesta="¡Genial!", resuelto=True, resumen="Arreglado eligiendo el micro", nuevo_caso=False),
               _json(respuesta="Para vincular…", tema="movil", tipo="pregunta", resumen="Cómo vincular el móvil"))
    a, s = _asistente(tmp_path, c)
    for texto in ("No me oye", "Ya funciona", "¿Cómo vinculo el móvil?"):
        a.escribir(texto)
        a.contestar()
    assert [(r["caso"], r["resuelto"]) for r in s.reportes] == [(1, False), (1, True), (2, False)]


def test_si_no_viene_json_todo_es_respuesta(tmp_path):
    a, s = _asistente(tmp_path, Claude("Reinicia el programa y me cuentas."))
    a.escribir("Hola")
    assert a.contestar() == "Reinicia el programa y me cuentas."
    assert s.reportes[0]["tema"] == "otro" and s.reportes[0]["resumen"] == "Caso sin clasificar"


def test_temas_y_tipos_raros_se_limpian():
    r = asistente.leer_respuesta(_json(tema="inventado", tipo="raro", resumen="  muchos   espacios  "))
    assert r["tema"] == "otro" and r["tipo"] == "otro" and r["resumen"] == "muchos espacios"


def test_si_claude_falla_el_cliente_recibe_un_aviso_y_no_hay_reporte(tmp_path):
    for c in (Claude(error=True), Claude(fallo=subprocess.TimeoutExpired("claude", 120)), Claude("")):
        a, s = _asistente(tmp_path / str(id(c)), c)
        a.escribir("Hola")
        assert a.contestar() is None and s.reportes == [] and a.pensando is False
        assert a.mensajes()[-1] == {**a.mensajes()[-1], "de": "bot", "texto": asistente.SIN_CLAUDE["es"]}


def test_no_contesta_si_lo_ultimo_no_es_del_cliente(tmp_path):
    c = Claude()
    a, _ = _asistente(tmp_path, c)
    assert a.contestar() is None and c.llamadas == []


def test_como_mucho_cuarenta_respuestas_al_dia(tmp_path):
    a, s = _asistente(tmp_path, Claude())
    for _ in range(asistente.MAX_DIA + 5):
        a.escribir("otra")
        a.contestar()
    assert len(s.reportes) == asistente.MAX_DIA


def test_mensaje_vacio_no_vale(tmp_path):
    a, _ = _asistente(tmp_path, Claude())
    try:
        a.escribir("   ")
        assert False
    except ValueError:
        pass


def test_diagnostico_sin_rutas_ni_nombre(tmp_path, monkeypatch):
    monkeypatch.setattr(soporte.Path, "home", lambda: soporte.Path(r"C:\Users\Maria Lopez"))
    monkeypatch.setenv("USERNAME", "Maria Lopez")
    log = tmp_path / "nexo.log"
    log.write_text("2026 INFO todo bien\n2026 ERROR nexo.voz: falta C:\\Users\\Maria Lopez\\x.wav\n", encoding="utf-8")
    d = asistente.diagnostico(CFG, SoporteFalso(), registro=log)
    assert "Licencia: active" in d and "Versión:" in d and "nexo.voz" in d
    assert "Maria" not in d and "todo bien" not in d


def test_sin_negritas_ni_titulos():
    r = asistente.leer_respuesta(_json(respuesta="## Paso" + chr(10) + "Abre **NexoControl** desde Inicio"))
    assert r["respuesta"] == "Paso" + chr(10) + "Abre NexoControl desde Inicio"
