import json
import time

from nexo import utilidades


def test_arp_cuenta_solo_aparatos_dinamicos():
    salida = """
Interfaz: 192.168.18.10 --- 0x7
  Dirección de Internet          Dirección física      Tipo
  192.168.18.1          a4-12-34-56-78-90     dinámico
  192.168.18.150        00-11-22-33-44-55     dinámico
  192.168.18.255        ff-ff-ff-ff-ff-ff     estático
  224.0.0.22            01-00-5e-00-00-16     estático
"""
    aparatos = utilidades.leer_arp(salida)
    assert [a["ip"] for a in aparatos] == ["192.168.18.1", "192.168.18.150"]
    assert aparatos[0]["mac"] == "a4:12:34:56:78:90"


def test_arp_en_ingles_tambien():
    salida = "  192.168.1.5   aa-bb-cc-dd-ee-ff   dynamic\n  192.168.1.255  ff-ff-ff-ff-ff-ff  static\n"
    assert [a["ip"] for a in utilidades.leer_arp(salida)] == ["192.168.1.5"]


def test_tiempo_por_horas_se_queda_con_las_proximas_12():
    horas = [f"2026-12-02T{h:02d}:00" for h in range(24)]
    datos = {"current": {"temperature_2m": 28.4, "weather_code": 2, "wind_speed_10m": 12, "relative_humidity_2m": 70},
             "hourly": {"time": horas, "temperature_2m": list(range(24)), "precipitation_probability": [5] * 24},
             "daily": {"temperature_2m_max": [31], "temperature_2m_min": [24], "sunrise": ["2026-12-02T05:10"],
                       "sunset": ["2026-12-02T17:40"]}}
    r = utilidades.resumir_tiempo(datos, "Lisboa", ahora="2026-12-02T09:30")
    assert "ciudad" not in r and r["temp"] == 28 and r["cielo"] == "parcialmente nublado"
    assert r["horas"][0]["hora"] == "09:00" and len(r["horas"]) == 12
    assert r["max"] == 31 and r["min"] == 24 and r["sol"] == ["05:10", "17:40"]
    en = utilidades.resumir_tiempo(datos, "Lisboa", ahora="2026-12-02T09:30", idioma="en")
    pt = utilidades.resumir_tiempo(datos, "Lisboa", ahora="2026-12-02T09:30", idioma="pt")
    assert en["cielo"] == "partly cloudy" and pt["cielo"] == "parcialmente nublado"


def test_velocidad_guarda_historial_limitado(tmp_path):
    u = utilidades.Utilidades({"ciudad": {}}, tmp_path)
    for i in range(35):
        u._guardar_velocidad({"bajada_mbps": i, "subida_mbps": 1, "ping_ms": 10, "momento": time.time()})
    h = json.loads((tmp_path / "velocidad.json").read_text(encoding="utf-8"))
    assert len(h) == utilidades.MAX_VELOCIDAD and h[-1]["bajada_mbps"] == 34


def test_datos_trae_todos_los_apartados(tmp_path, monkeypatch):
    monkeypatch.setattr(utilidades, "_grafica", lambda: {"uso": 12.5, "memoria_mb": 900})
    monkeypatch.setattr(utilidades, "_aparatos", lambda: [{"ip": "192.168.18.1", "mac": "a"}])
    (tmp_path / "listas.json").write_text(json.dumps({"compra": ["pan"]}), encoding="utf-8")
    u = utilidades.Utilidades({"ciudad": {}}, tmp_path)
    u.datos()
    time.sleep(0.3)  # lo lento se lee en otro hilo
    d = u.datos()
    for clave in ("nucleos", "procesos", "discos", "red", "encendido_s", "bateria", "grafica", "aparatos",
                  "tiempo", "agenda", "listas", "velocidad"):
        assert clave in d, clave
    assert d["listas"] == {"compra": ["pan"]}
    assert d["tiempo"] is None  # sin ciudad no se inventa
    assert d["grafica"] == {"uso": 12.5, "memoria_mb": 900} and d["aparatos"][0]["ip"] == "192.168.18.1"
    assert isinstance(d["nucleos"], list) and d["nucleos"]


def test_windows_11_aunque_el_registro_diga_10():
    assert utilidades.nombre_windows("Windows 10 Pro", 22631, "23H2") == "Windows 11 Pro 23H2"
    assert utilidades.nombre_windows("Windows 10 Pro", 19045, "22H2") == "Windows 10 Pro 22H2"


def test_sistema_de_este_ordenador():
    d = utilidades._sistema()
    assert d["nombre"] and d.get("so", "").startswith("Windows")
