"""PayPal como plataforma de cobro del plan Pro (suscripción mensual).

La clave de licencia es el número de la suscripción de PayPal (empieza por «I-»): PayPal se lo da al cliente al pagar y
sale en su recibo. El servidor pregunta a PayPal si sigue activa. Si el cliente la cancela, conserva el servicio hasta
que acaba el mes que ya pagó.

Variables: PAYPAL_CLIENT_ID, PAYPAL_SECRET (la app de developer.paypal.com), PAYPAL_PLAN (P-…; varios separados por comas: la oferta de 20 $ los 3 primeros meses y el de 20 $ de alta y 5 $/mes)
y PAYPAL_API (https://api-m.sandbox.paypal.com para pruebas; por defecto la real).

    python -m pro.paypal crear-plan      (una vez: crea el producto y el plan mensual y dice su número)
"""
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from .licencias import ClaveNoValida

API = "https://api-m.paypal.com"
SUSCRIPCION = re.compile(r"^I-[A-Z0-9]{6,20}$")
DIAS_PAGADOS = 31  # tras cancelar, el mes que ya pagó
DIAS_OFERTA = 93   # tras cancelar en la oferta (3 meses pagados de una vez)


class PayPal:
    def __init__(self, cliente: str | None = None, secreto: str | None = None, plan: str | None = None,
                 api: str | None = None, espera: float = 20):
        self.cliente = cliente if cliente is not None else os.environ.get("PAYPAL_CLIENT_ID", "")
        self.secreto = secreto if secreto is not None else os.environ.get("PAYPAL_SECRET", "")
        self.plan = plan if plan is not None else os.environ.get("PAYPAL_PLAN", "")
        # PAYPAL_PLAN puede llevar varios planes separados por comas (p. ej. la oferta y el normal): valen todos
        self.planes = {p.strip() for p in self.plan.split(",") if p.strip()}
        if not (self.cliente and self.secreto):
            raise RuntimeError("Faltan PAYPAL_CLIENT_ID y PAYPAL_SECRET")
        self.api = (api or os.environ.get("PAYPAL_API") or API).rstrip("/")
        self.espera = espera
        self._token, self._caduca = "", 0.0

    def _permiso(self) -> str:
        if self._token and time.time() < self._caduca - 60:
            return self._token
        basico = base64.b64encode(f"{self.cliente}:{self.secreto}".encode()).decode()
        req = urllib.request.Request(f"{self.api}/v1/oauth2/token", data=b"grant_type=client_credentials",
                                     method="POST", headers={"Authorization": f"Basic {basico}",
                                                             "Content-Type": "application/x-www-form-urlencoded",
                                                             "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.espera) as r:
                d = json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise OSError(f"PayPal no da permiso ({e.code})") from None
        self._token, self._caduca = d["access_token"], time.time() + float(d.get("expires_in", 3000))
        return self._token

    def _pedir(self, metodo: str, ruta: str, cuerpo: dict | None = None) -> dict:
        req = urllib.request.Request(f"{self.api}{ruta}", method=metodo,
                                     data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                     headers={"Authorization": f"Bearer {self._permiso()}",
                                              "Content-Type": "application/json", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=self.espera) as r:
            return json.loads(r.read() or b"{}")

    def _suscripcion(self, clave: str) -> dict | None:
        if not SUSCRIPCION.match(clave or ""):
            return None
        try:
            return self._pedir("GET", f"/v1/billing/subscriptions/{clave}")
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            raise OSError(f"PayPal no contesta ({e.code})") from None

    def _estado(self, s: dict | None) -> str:
        if not s or (self.planes and s.get("plan_id") not in self.planes):
            return "expired"
        if s.get("status") == "ACTIVE":
            return "active"
        if s.get("status") == "CANCELLED":
            pago = ((s.get("billing_info") or {}).get("last_payment") or {}).get("time", "")
            try:
                cuando = datetime.fromisoformat(pago.replace("Z", "+00:00"))
            except ValueError:
                return "expired"
            ciclos = (s.get("billing_info") or {}).get("cycle_executions") or []
            hechos = {c.get("tenure_type"): c.get("cycles_completed", 0) for c in ciclos}
            dias = DIAS_OFERTA if hechos.get("TRIAL") and not hechos.get("REGULAR") else DIAS_PAGADOS
            if datetime.now(timezone.utc) - cuando < timedelta(days=dias):
                return "active"
        return "expired"

    def activar(self, clave: str, nombre: str) -> dict:
        if self._estado(self._suscripcion((clave or "").strip())) != "active":
            raise ClaveNoValida("Esa clave no es una suscripción de NexoControl Pro activa en PayPal")
        return {"estado": "active", "instancia": ""}

    def validar(self, clave: str, instancia: str) -> str:
        return self._estado(self._suscripcion(clave))

    def crear_plan(self, precio: str = "9", moneda: str = "EUR", alta: str | None = None) -> str:
        """Plan mensual; con «alta», además una cuota única al comprar (la cobra PayPal en el primer pago)."""
        prod = self._pedir("POST", "/v1/catalogs/products", {
            "name": "NexoControl Pro", "type": "SERVICE", "category": "SOFTWARE",
            "description": "Use NexoControl from your phone, anywhere, through our server.",
            "home_url": "https://getnexocontrol.com"})
        plan = self._pedir("POST", "/v1/billing/plans", {
            "product_id": prod["id"], "name": "NexoControl Pro (monthly)", "status": "ACTIVE",
            "billing_cycles": [{"frequency": {"interval_unit": "MONTH", "interval_count": 1}, "tenure_type": "REGULAR",
                                "sequence": 1, "total_cycles": 0,
                                "pricing_scheme": {"fixed_price": {"value": precio, "currency_code": moneda}}}],
            "payment_preferences": {"auto_bill_outstanding": True, "payment_failure_threshold": 1,
                                    **({"setup_fee": {"value": alta, "currency_code": moneda},
                                        "setup_fee_failure_action": "CANCEL"} if alta else {})}})
        return plan["id"]

    def crear_plan_oferta(self, producto: str, oferta: str = "20", meses: int = 3, precio: str = "5",
                          moneda: str = "USD") -> str:
        """Plan con oferta de entrada: «oferta» por los primeros «meses» (un solo cobro) y después «precio» al mes."""
        plan = self._pedir("POST", "/v1/billing/plans", {
            "product_id": producto, "name": f"NexoControl Pro ({oferta} {moneda} first {meses} months)", "status": "ACTIVE",
            "billing_cycles": [
                {"frequency": {"interval_unit": "MONTH", "interval_count": meses}, "tenure_type": "TRIAL", "sequence": 1,
                 "total_cycles": 1, "pricing_scheme": {"fixed_price": {"value": oferta, "currency_code": moneda}}},
                {"frequency": {"interval_unit": "MONTH", "interval_count": 1}, "tenure_type": "REGULAR", "sequence": 2,
                 "total_cycles": 0, "pricing_scheme": {"fixed_price": {"value": precio, "currency_code": moneda}}}],
            "payment_preferences": {"auto_bill_outstanding": True, "payment_failure_threshold": 1}})
        return plan["id"]


if __name__ == "__main__":
    if sys.argv[1:2] == ["crear-oferta"]:  # crear-oferta PROD-… → plan de 20 $ los 3 primeros meses y 5 $/mes
        print(PayPal().crear_plan_oferta(sys.argv[2]))
    if sys.argv[1:2] == ["crear-plan"]:  # crear-plan [cuota de alta]
        print(PayPal().crear_plan(alta=sys.argv[2] if len(sys.argv) > 2 else None))
    else:
        print(__doc__)
