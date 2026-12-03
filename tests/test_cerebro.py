import json
import sys

from nexo import cerebro, config


def cfg_base(tmp_path):
    c = config.cargar(tmp_path / "no.json")
    c["idioma"] = "es"  # las pruebas comparan con los avisos en español
    c["claude"]["ejecutable"] = str(tmp_path / "claude.exe")
    return c


def test_orden_basica(tmp_path):
    o = cerebro.orden(cfg_base(tmp_path), None)
    assert o[0] == str(tmp_path / "claude.exe") and "-p" in o
    assert o[o.index("--output-format") + 1] == "stream-json" and "--verbose" in o
    # el usuario quiere que pueda hacer cualquier cosa: permisos completos
    assert o[o.index("--permission-mode") + 1] == "bypassPermissions"
    assert "--allowedTools" not in o and "--tools" not in o
    # pero lo irreparable sigue prohibido
    prohibidas = o[o.index("--disallowedTools") + 1]
    for p in ("Bash(diskpart*)", "Bash(format *)", "Bash(rm -rf /*)"):
        assert p in prohibidas
    # carga todo lo instalado en Claude Code: habilidades, complementos y conectores
    assert "--strict-mcp-config" not in o and "--mcp-config" not in o
    # proceso que se queda abierto: preguntas por la entrada en stream-json
    assert o[o.index("--input-format") + 1] == "stream-json"
    assert "--resume" not in o


def test_orden_con_sesion_usa_resume(tmp_path):
    o = cerebro.orden(cfg_base(tmp_path), "abc-123")
    assert o[o.index("--resume") + 1] == "abc-123"


def test_hooks_desactivados_para_no_hablar_dos_veces(tmp_path):
    o = cerebro.orden(cfg_base(tmp_path), None)
    assert json.loads(o[o.index("--settings") + 1])["disableAllHooks"] is True


def test_entorno_sin_clave_de_api(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert "ANTHROPIC_API_KEY" not in cerebro.entorno()


def test_leer_resultado_bien():
    lineas = [
        json.dumps({"type": "system", "subtype": "init", "session_id": "s1"}),
        json.dumps({"type": "result", "is_error": False, "result": "Todo bien.", "session_id": "s1"}),
    ]
    assert cerebro.leer_resultado(lineas) == {"texto": "Todo bien.", "sesion": "s1", "error": None}


def test_leer_resultado_sin_cupo():
    lineas = [json.dumps({"type": "result", "is_error": True, "result": "You've hit your usage limit", "session_id": "s"})]
    r = cerebro.leer_resultado(lineas)
    assert r["error"] == "cupo" and r["texto"] == cerebro.FRASES["cupo"]


def test_leer_resultado_sin_linea_result():
    assert cerebro.leer_resultado(["basura"])["error"] == "otro"


def cerebro_falso(tmp_path, segundos=10):
    from pathlib import Path
    f = Path(__file__).parent / "falso_claude.py"
    c = cfg_base(tmp_path)
    c["claude"]["ejecutable"] = [sys.executable, str(f)]
    c["claude"]["segundos_max"] = segundos
    return c


async def test_preguntar_usa_el_mismo_proceso(tmp_path):
    cer = cerebro.Cerebro(cerebro_falso(tmp_path), tmp_path / "sesion.json")
    r1 = await cer.preguntar("hola")
    r2 = await cer.preguntar("adiós")
    assert r1.startswith("Hecho: hola") and r2.startswith("Hecho: adiós")
    assert r1.split("(")[1] == r2.split("(")[1]  # mismo pid
    await cer.cerrar()


async def test_preguntar_guarda_la_sesion(tmp_path):
    c = cerebro_falso(tmp_path)
    cer = cerebro.Cerebro(c, tmp_path / "sesion.json")
    await cer.preguntar("abre la calculadora")
    await cer.cerrar()
    assert cerebro.Cerebro(c, tmp_path / "sesion.json").sesion == "ses-9"


async def test_si_tarda_contesta_y_reinicia(tmp_path):
    cer = cerebro.Cerebro(cerebro_falso(tmp_path, segundos=1), tmp_path / "sesion.json")
    assert await cer.preguntar("duerme") == cerebro.FRASES["tiempo"]
    cer.cfg["claude"]["segundos_max"] = 10
    assert (await cer.preguntar("otra")).startswith("Hecho: otra")
    await cer.cerrar()


async def test_si_el_proceso_muere_contesta_y_reinicia(tmp_path):
    cer = cerebro.Cerebro(cerebro_falso(tmp_path), tmp_path / "sesion.json")
    assert await cer.preguntar("muere") == cerebro.FRASES["otro"]
    assert (await cer.preguntar("sigue")).startswith("Hecho: sigue")
    await cer.cerrar()


def test_cli_simular_no_borra_y_responde_json(tmp_path, monkeypatch):
    import nexo_cli
    monkeypatch.setenv("TEMP", str(tmp_path))
    r = nexo_cli.main(["simular", "temporales"])
    assert r["tipo"] == "temporales" and r["ficheros"] == 0


def test_cli_orden_desconocida():
    import nexo_cli
    assert "error" in nexo_cli.main(["borra-todo"])


async def test_conversacion_caducada_se_olvida_y_sigue(tmp_path):
    import json as j
    (tmp_path / "sesion.json").write_text(j.dumps({"sesion": "caducada"}))
    cer = cerebro.Cerebro(cerebro_falso(tmp_path), tmp_path / "sesion.json")
    assert (await cer.preguntar("hola")).startswith("Hecho: hola")
    assert cer.sesion == "ses-9"
    await cer.cerrar()


async def test_olvidar_mientras_piensa_no_rompe_nada(tmp_path):
    import asyncio
    cer = cerebro.Cerebro(cerebro_falso(tmp_path), tmp_path / "sesion.json")
    pregunta = asyncio.ensure_future(cer.preguntar("lento"))
    await asyncio.sleep(0.3)
    await cer.olvidar()
    assert (await pregunta).startswith("Hecho: lento")
    assert cer.sesion is None and not (tmp_path / "sesion.json").exists()
    assert (await cer.preguntar("otra")).startswith("Hecho: otra")
    await cer.cerrar()


def test_cli_ventanas_y_delante():
    import nexo_cli
    r = nexo_cli.main(["ventanas"])
    assert "ventanas" in r and isinstance(r["ventanas"], list)
    assert "error" in nexo_cli.main(["delante", "programa-que-no-existe-xyz"])


def test_cli_avisos_y_listas(tmp_path, monkeypatch):
    import nexo_cli
    from nexo import config as cfgmod
    monkeypatch.setattr(cfgmod, "DATOS", tmp_path)
    r = nexo_cli.main(["aviso", "temporizador", "+300", "la", "pasta"])
    assert r["apuntado"]["texto"] == "la pasta" and r["apuntado"]["tipo"] == "temporizador"
    r = nexo_cli.main(["aviso", "alarma", "2030-01-02T07:30", "despertarse", "--diario"])
    assert r["apuntado"]["repetir"] == "diario" and r["apuntado"]["cuando"] == "2030-01-02T07:30:00"
    assert len(nexo_cli.main(["avisos"])["avisos"]) == 2
    assert "error" in nexo_cli.main(["aviso", "alarma", "mañana", "x"])
    i = nexo_cli.main(["avisos"])["avisos"][0]["id"]
    assert nexo_cli.main(["quitar-aviso", i]) == {"quitado": True}
    nexo_cli.main(["lista", "compra", "añadir", "pan", "de", "molde"])
    assert nexo_cli.main(["lista", "compra"]) == {"lista": "compra", "cosas": ["pan de molde"]}
    assert nexo_cli.main(["lista", "compra", "quitar", "pan de molde"])["cosas"] == []


async def test_respuesta_suelta_de_una_tarea_en_segundo_plano_no_se_cuela(tmp_path):
    cer = cerebro.Cerebro(cerebro_falso(tmp_path), tmp_path / "sesion.json")
    try:
        assert (await cer.preguntar("con-aviso")).startswith("Hecho: con-aviso")
        assert (await cer.preguntar("hola")).startswith("Hecho: hola")
        assert (await cer.preguntar("otra")).startswith("Hecho: otra")
    finally:
        await cer.cerrar()


def test_orden_pide_eco_de_los_mensajes(tmp_path):
    assert "--replay-user-messages" in cerebro.orden(cfg_base(tmp_path), None)


def test_entorno_sin_variables_de_la_sesion_que_lo_arranco(monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_ENTRYPOINT", "claude-vscode")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "otra")
    monkeypatch.setenv("CLAUDECODE", "1")
    e = cerebro.entorno()
    assert not any(k.startswith("CLAUDE") for k in e)


def test_el_cerebro_usa_las_instrucciones_rellenadas(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATOS", tmp_path)
    c = cfg_base(tmp_path)
    c["ciudad"] = {"nombre": "Lisboa"}
    o = cerebro.orden(c, None)
    ruta = o[o.index("--append-system-prompt-file") + 1]
    assert ruta.startswith(str(tmp_path)) and "Lisboa" in open(ruta, encoding="utf-8").read()


def test_matar_no_usa_tubos_y_tiene_tiempo_maximo(tmp_path, monkeypatch):
    """Con tubos, otro programa que arranca a la vez puede heredarlos y Nexo se queda colgado para siempre."""
    import subprocess as sp
    vistos = []

    def run(orden, **kw):
        vistos.append(kw)
        raise sp.TimeoutExpired(orden, kw.get("timeout"))

    monkeypatch.setattr(cerebro.subprocess, "run", run)
    cer = cerebro.Cerebro(cerebro_falso(tmp_path), tmp_path / "sesion.json")

    class Proc:
        returncode, pid = None, 1234
    cer._proc = Proc()
    cer._matar()  # aunque taskkill no conteste, sigue
    assert cer._proc is None
    kw = vistos[0]
    assert "capture_output" not in kw and kw["stdout"] is sp.DEVNULL and kw["stderr"] is sp.DEVNULL and kw["timeout"]
