"""El tiempo con Open-Meteo (gratis, sin cuenta ni clave): https://open-meteo.com/en/docs"""
import json
import urllib.parse
import urllib.request

# Códigos WMO de Open-Meteo, en cada idioma
_CIELO_EN = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "foggy", 48: "foggy", 51: "drizzle",
             53: "drizzle", 55: "heavy drizzle", 61: "light rain", 63: "rain", 65: "heavy rain", 80: "showers", 81: "showers",
             82: "heavy showers", 95: "thunderstorms", 96: "thunderstorms with hail", 99: "thunderstorms with hail"}
_CIELO_PT = {0: "céu limpo", 1: "quase limpo", 2: "parcialmente nublado", 3: "nublado", 45: "com neblina", 48: "com neblina",
             51: "com garoa", 53: "com garoa", 55: "com garoa forte", 61: "com chuva fraca", 63: "com chuva",
             65: "com chuva forte", 80: "com pancadas de chuva", 81: "com pancadas de chuva", 82: "com pancadas fortes",
             95: "com tempestade", 96: "com tempestade e granizo", 99: "com tempestade e granizo"}
_FRASE = {
    "es": ("En {ciudad} ahora hace {t} grados{cielo}. Hoy máxima de {max} y mínima de {min}",
           ", con un {lluvia} % de probabilidad de lluvia"),
    "en": ("In {ciudad} it's {t} degrees now{cielo}. Today a high of {max} and a low of {min}", ", with a {lluvia} % chance of rain"),
    "pt": ("Em {ciudad} agora faz {t} graus{cielo}. Hoje máxima de {max} e mínima de {min}", ", com {lluvia} % de chance de chuva"),
}
_CIELO = {
    0: "despejado", 1: "casi despejado", 2: "parcialmente nublado", 3: "nublado",
    45: "con niebla", 48: "con niebla", 51: "con llovizna", 53: "con llovizna", 55: "con llovizna fuerte",
    61: "con lluvia débil", 63: "con lluvia", 65: "con lluvia fuerte", 80: "con chubascos", 81: "con chubascos",
    82: "con chubascos fuertes", 95: "con tormenta", 96: "con tormenta y granizo", 99: "con tormenta y granizo",
}


def url(lat: float, lon: float) -> str:
    q = {"latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 1,
         "current": "temperature_2m,weather_code,wind_speed_10m",
         "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max"}
    return "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q)


def consultar(lat: float, lon: float) -> dict | None:
    try:
        with urllib.request.urlopen(url(lat, lon), timeout=8) as r:
            return json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError):
        return None


def frase(datos: dict, ciudad: str, idioma: str = "es") -> str:
    idioma = idioma if idioma in _FRASE else "en"
    c, d = datos["current"], datos["daily"]
    cielo = {"es": _CIELO, "en": _CIELO_EN, "pt": _CIELO_PT}[idioma].get(c.get("weather_code"), "")
    lluvia = (d.get("precipitation_probability_max") or [None])[0]
    base, con_lluvia = _FRASE[idioma]
    texto = base.format(ciudad=ciudad, t=round(c["temperature_2m"]), cielo=", " + cielo if cielo else "",
                        max=round(d["temperature_2m_max"][0]), min=round(d["temperature_2m_min"][0]))
    if lluvia is not None:
        texto += con_lluvia.format(lluvia=lluvia)
    return texto + "."
