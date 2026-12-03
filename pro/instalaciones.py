"""Panel del dueño: cada programa instalado avisa cada pocos minutos (latido) con su número de instalación, versión,
sistema, idioma, clave de licencia y cuánto se ha usado. Con eso salen las estadísticas, quién está conectado y si su
licencia está pagada. Además los programas mandan solos sus errores y, por cada caso que atiende el asistente del
«Servicio técnico», un reporte: tema, tipo, si se resolvió y una línea de resumen. Las conversaciones no salen del PC
del cliente.

El número de instalación lo crea cada programa al azar (32 cifras hexadecimales): no lleva nombre ni datos personales.
"""
import hashlib
import json
import re
import sqlite3
import threading
import time
from collections import Counter
from pathlib import Path

ID = re.compile(r"^[a-f0-9]{32}$")
VERSION = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}$")
CONECTADA = 12 * 60          # ha avisado en los últimos 12 minutos (el programa avisa cada 5)
GUARDAR_LICENCIA = 3600      # lo que dice la plataforma de cobros se guarda una hora
RECIENTE = 30 * 86400        # para contar versiones, idiomas y pagos: las vistas en 30 días
POR_CLAVE = 3                # ordenadores por licencia
CONSULTAS_NUEVAS = 10        # claves nunca vistas que se preguntan a la plataforma de cobros por minuto (claves inventadas)
USOS = ("voz", "vscode", "ia", "movil", "pantalla", "manos")
MAX_ERROR = 8000
TEMAS = ("voz", "vscode", "claude", "movil", "pantalla", "tele", "arranque", "instalacion", "servicios",
         "licencia_pago", "whatsapp_gmail", "ia", "otro")
TIPOS = ("pregunta", "queja", "fallo", "otro")
MAX_RESUMEN = 300


def _txt(v, largo: int) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(v or "")).strip()[:largo]


class Instalaciones:
    def __init__(self, ruta: Path, reloj=time.time):
        self.reloj = reloj
        self._consultas_nuevas: list = []  # cuándo se preguntó por una clave nunca vista
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(ruta), check_same_thread=False)
        self.cerrojo = threading.Lock()
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS instalaciones (
                id TEXT PRIMARY KEY, clave TEXT NOT NULL DEFAULT '', version TEXT, so TEXT, idioma TEXT, pais TEXT,
                primera REAL NOT NULL, ultima REAL NOT NULL, licencia TEXT NOT NULL DEFAULT 'none',
                comprobada REAL NOT NULL DEFAULT 0, pagada_alguna_vez INTEGER NOT NULL DEFAULT 0,
                latidos INTEGER NOT NULL DEFAULT 0, usos TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS dias (dia TEXT NOT NULL, id TEXT NOT NULL, PRIMARY KEY (dia, id));
            CREATE TABLE IF NOT EXISTS errores (
                id INTEGER PRIMARY KEY, instalacion TEXT NOT NULL, version TEXT, huella TEXT NOT NULL, texto TEXT NOT NULL,
                veces INTEGER NOT NULL, primero REAL NOT NULL, ultimo REAL NOT NULL, visto INTEGER NOT NULL DEFAULT 0,
                UNIQUE (instalacion, huella));
            CREATE TABLE IF NOT EXISTS reportes (
                instalacion TEXT NOT NULL, caso INTEGER NOT NULL, tema TEXT NOT NULL, tipo TEXT NOT NULL,
                resuelto INTEGER NOT NULL, resumen TEXT NOT NULL, version TEXT, idioma TEXT,
                creado REAL NOT NULL, actualizado REAL NOT NULL, PRIMARY KEY (instalacion, caso));""")
        self.db.commit()

    # --- latido ---------------------------------------------------------------------------------------------------
    def _id(self, d: dict) -> str:
        id_ = str(d.get("instalacion") or "")
        if not ID.match(id_):
            raise ValueError("Número de instalación no válido")
        return id_

    def _existe(self, id_: str) -> bool:
        return self.db.execute("SELECT 1 FROM instalaciones WHERE id = ?", (id_,)).fetchone() is not None

    def existe(self, id_: str) -> bool:
        with self.cerrojo:
            return bool(ID.match(id_ or "")) and self._existe(id_)

    def _licencia(self, id_: str, clave: str, cobros, ahora: float) -> tuple:
        if not clave:
            return "none", 0
        (otras,) = self.db.execute("SELECT COUNT(*) FROM instalaciones WHERE clave = ? AND id != ? AND ultima > ?",
                                   (clave, id_, ahora - RECIENTE)).fetchone()
        if otras >= POR_CLAVE:
            return "limite", 0
        fila = self.db.execute("SELECT licencia, comprobada FROM instalaciones WHERE clave = ? AND licencia != 'limite'"
                               " ORDER BY comprobada DESC LIMIT 1", (clave,)).fetchone()
        if fila and ahora - fila[1] < GUARDAR_LICENCIA:
            return fila[0], fila[1]
        if not fila or not fila[1]:  # clave que la plataforma no ha confirmado nunca: pocas consultas por minuto, que unas claves inventadas no saturen la plataforma
            self._consultas_nuevas = [t for t in self._consultas_nuevas if ahora - t < 60]
            if len(self._consultas_nuevas) >= CONSULTAS_NUEVAS:
                return "desconocida", 0
            self._consultas_nuevas.append(ahora)
        try:
            return cobros.validar(clave, ""), ahora
        except Exception:  # noqa: BLE001 - si la plataforma no contesta, nadie se queda sin programa
            return (fila[0], fila[1]) if fila else ("desconocida", 0)

    def latido(self, d: dict, cobros) -> dict:
        id_ = self._id(d)
        clave = _txt(d.get("clave"), 64)
        version = str(d.get("version") or "")
        version = version if VERSION.match(version) else "?"
        so, idioma, pais = _txt(d.get("so"), 60), _txt(d.get("idioma"), 8), _txt(d.get("pais"), 2).upper()
        usos = d.get("usos") if isinstance(d.get("usos"), dict) else {}
        with self.cerrojo:
            ahora = self.reloj()
            fila = self.db.execute("SELECT licencia, comprobada, clave, usos FROM instalaciones WHERE id = ?", (id_,)).fetchone()
            licencia, comprobada = self._licencia(id_, clave, cobros, ahora)  # comprobada: cuándo lo dijo la plataforma
            total = json.loads(fila[3]) if fila else {}
            for k in USOS:
                n = usos.get(k)
                if isinstance(n, int) and not isinstance(n, bool) and 0 < n <= 10_000:
                    total[k] = total.get(k, 0) + n
            if fila:
                self.db.execute("""UPDATE instalaciones SET clave=?, version=?, so=?, idioma=?, pais=COALESCE(NULLIF(?, ''), pais),
                    ultima=?, licencia=?, comprobada=?, pagada_alguna_vez=MAX(pagada_alguna_vez, ?), latidos=latidos+1, usos=?
                    WHERE id=?""", (clave, version, so, idioma, pais, ahora, licencia, comprobada,
                                    int(licencia == "active"), json.dumps(total), id_))
            else:
                self.db.execute("INSERT INTO instalaciones VALUES (?,?,?,?,?,?,?,?,?,?,?,1,?)",
                                (id_, clave, version, so, idioma, pais, ahora, ahora, licencia, comprobada,
                                 int(licencia == "active"), json.dumps(total)))
            self.db.execute("INSERT OR IGNORE INTO dias VALUES (?, ?)", (time.strftime("%Y-%m-%d", time.gmtime(ahora)), id_))
            self.db.commit()
        return {"licencia": licencia}

    # --- lo que ve el dueño ---------------------------------------------------------------------------------------
    def lista(self) -> list:
        ahora = self.reloj()
        filas = self.db.execute("""SELECT i.id, i.version, i.so, i.idioma, i.pais, i.licencia, i.primera, i.ultima, i.latidos, i.clave,
            (SELECT COUNT(*) FROM errores e WHERE e.instalacion = i.id AND e.visto = 0),
            (SELECT COUNT(*) FROM reportes r WHERE r.instalacion = i.id)
            FROM instalaciones i ORDER BY i.ultima DESC""").fetchall()
        return [{"id": f[0], "version": f[1], "so": f[2], "idioma": f[3], "pais": f[4], "licencia": f[5], "primera": f[6],
                 "ultima": f[7], "latidos": f[8], "clave": f[9], "errores": f[10], "casos": f[11], "conectada": ahora - f[7] < CONECTADA}
                for f in filas]

    def estadisticas(self, precio_alta: float = 20, precio_mes: float = 5) -> dict:
        ahora = self.reloj()
        hoy = int(ahora // 86400)
        filas = self.db.execute("SELECT id, clave, version, so, idioma, pais, licencia, primera, ultima, pagada_alguna_vez, usos"
                                " FROM instalaciones").fetchall()
        recientes = [f for f in filas if ahora - f[8] < RECIENTE]
        pagando = {f[1] for f in recientes if f[6] == "active" and f[1]}
        pagadas = {f[1] for f in filas if f[9] and f[1]}
        activas = {f[1] for f in filas if f[6] == "active" and f[1]}
        bajas = {f[1] for f in filas if f[9] and f[1] and f[6] == "expired"} - activas
        usos = Counter()
        for f in filas:
            usos.update(json.loads(f[10] or "{}"))
        cuenta = lambda i: dict(Counter(f[i] or "?" for f in recientes).most_common())  # noqa: E731
        altas = Counter(int(f[7] // 86400) for f in filas)
        fechas = [time.strftime("%Y-%m-%d", time.gmtime((hoy - i) * 86400)) for i in range(29, -1, -1)]
        dias_dict = dict(self.db.execute("SELECT dia, COUNT(*) FROM dias WHERE dia >= ? GROUP BY dia", (fechas[0],)).fetchall())
        (errores_nuevos,) = self.db.execute("SELECT COUNT(*) FROM errores WHERE visto = 0").fetchone()
        (sin_resolver,) = self.db.execute("SELECT COUNT(*) FROM reportes WHERE resuelto = 0 AND actualizado > ?",
                                          (ahora - RECIENTE,)).fetchone()
        return {
            "total": len(filas),
            "conectadas": sum(1 for f in filas if ahora - f[8] < CONECTADA),
            "activas_hoy": sum(1 for f in filas if ahora - f[8] < 86400),
            "activas_7d": sum(1 for f in filas if ahora - f[8] < 7 * 86400),
            "activas_30d": len(recientes),
            "pagando": len(pagando), "bajas": len(bajas),
            "sin_licencia": sum(1 for f in recientes if f[6] == "none"),
            "caducadas": sum(1 for f in recientes if f[6] == "expired"),
            "ingreso_mes": len(pagando) * precio_mes, "ingreso_altas": len(pagadas) * precio_alta,
            "versiones": cuenta(2), "sistemas": cuenta(3), "idiomas": cuenta(4), "paises": cuenta(5),
            "usos": {k: usos[k] for k in USOS if usos.get(k)},
            "fechas": fechas,
            "altas_por_dia": [altas.get(hoy - i, 0) for i in range(29, -1, -1)],
            "activos_por_dia": [dias_dict.get(d, 0) for d in fechas],
            "errores_nuevos": errores_nuevos, "casos_sin_resolver": sin_resolver,
        }

    # --- errores --------------------------------------------------------------------------------------------------
    def error(self, d: dict) -> None:
        id_ = self._id(d)
        texto = str(d.get("texto") or "").replace("\x00", "").strip()[:MAX_ERROR]
        if not texto:
            raise ValueError("Error vacío")
        version = str(d.get("version") or "")
        version = version if VERSION.match(version) else "?"
        huella = hashlib.sha256(f"{version}\n{texto}".encode()).hexdigest()[:24]
        with self.cerrojo:
            if not self._existe(id_):
                raise ValueError("Instalación desconocida")
            ahora = self.reloj()
            self.db.execute("""INSERT INTO errores (instalacion, version, huella, texto, veces, primero, ultimo, visto)
                VALUES (?,?,?,?,1,?,?,0) ON CONFLICT (instalacion, huella) DO UPDATE SET veces = veces + 1, ultimo = ?, visto = 0""",
                            (id_, version, huella, texto, ahora, ahora, ahora))
            self.db.commit()

    def errores(self, limite: int = 200) -> list:
        filas = self.db.execute("SELECT id, instalacion, version, texto, veces, primero, ultimo, visto FROM errores"
                                " ORDER BY visto, ultimo DESC LIMIT ?", (limite,)).fetchall()
        return [{"id": f[0], "instalacion": f[1], "version": f[2], "texto": f[3], "veces": f[4], "primero": f[5],
                 "ultimo": f[6], "visto": bool(f[7])} for f in filas]

    def error_visto(self, id_error: int) -> None:
        with self.cerrojo:
            self.db.execute("UPDATE errores SET visto = 1 WHERE id = ?", (int(id_error),))
            self.db.commit()

    # --- reportes del asistente del servicio técnico ---------------------------------------------------------------
    def reporte(self, d: dict) -> None:
        """Un caso atendido por el asistente: se crea la primera vez y se actualiza con cada respuesta."""
        id_ = self._id(d)
        caso = d.get("caso")
        if not isinstance(caso, int) or isinstance(caso, bool) or not 0 < caso < 1_000_000:
            raise ValueError("Caso no válido")
        tema = d.get("tema") if d.get("tema") in TEMAS else "otro"
        tipo = d.get("tipo") if d.get("tipo") in TIPOS else "otro"
        resumen = _txt(d.get("resumen"), MAX_RESUMEN)
        if not resumen:
            raise ValueError("Resumen vacío")
        version = str(d.get("version") or "")
        version = version if VERSION.match(version) else "?"
        with self.cerrojo:
            if not self._existe(id_):
                raise ValueError("Instalación desconocida")
            ahora = self.reloj()
            self.db.execute("""INSERT INTO reportes VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT (instalacion, caso) DO UPDATE SET
                tema=excluded.tema, tipo=excluded.tipo, resuelto=excluded.resuelto, resumen=excluded.resumen,
                version=excluded.version, actualizado=excluded.actualizado""",
                            (id_, caso, tema, tipo, int(d.get("resuelto") is True), resumen, version,
                             _txt(d.get("idioma"), 8), ahora, ahora))
            self.db.commit()

    def reportes(self, dias: int = 30, limite: int = 300) -> dict:
        """Resumen para el dueño: cuántos casos de cada tema y tipo, cuántos sin resolver y la lista de resúmenes."""
        ahora = self.reloj()
        filas = self.db.execute("SELECT tema, tipo, resuelto, resumen, version, idioma, creado, actualizado FROM reportes"
                                " WHERE actualizado > ? ORDER BY actualizado DESC", (ahora - dias * 86400,)).fetchall()
        por_tema = {}
        for f in filas:
            t = por_tema.setdefault(f[0], {"total": 0, "resueltos": 0, "quejas": 0, "fallos": 0, "preguntas": 0})
            t["total"] += 1
            t["resueltos"] += f[2]
            t[{"queja": "quejas", "fallo": "fallos", "pregunta": "preguntas"}.get(f[1], "total")] += 0 if f[1] == "otro" else 1
        hoy = int(ahora // 86400)
        por_dia = Counter(int(f[6] // 86400) for f in filas)
        return {
            "dias": dias, "total": len(filas),
            "resueltos": sum(f[2] for f in filas), "sin_resolver": sum(1 for f in filas if not f[2]),
            "por_tipo": dict(Counter(f[1] for f in filas).most_common()),
            "por_tema": dict(sorted(por_tema.items(), key=lambda kv: -kv[1]["total"])),
            "por_dia": [por_dia.get(hoy - i, 0) for i in range(dias - 1, -1, -1)],
            "casos": [{"tema": f[0], "tipo": f[1], "resuelto": bool(f[2]), "resumen": f[3], "version": f[4],
                       "idioma": f[5], "creado": f[6], "actualizado": f[7]} for f in filas[:limite]],
        }
