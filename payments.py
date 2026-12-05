"""MyFatoorah payment integration (API v2).

The owner sets the mode and keys in the dashboard (Dashboard → الدفع, setting `payment`: mode + key_test + key_live).
Without that, the env vars PAYMENT_MODE / MYFATOORAH_API_KEY are used.

Modes:
  mock  – no real gateway; a local fake payment page, for development.
  test  – MyFatoorah sandbox (https://apitest.myfatoorah.com) with a test API key.
  live  – real payments (https://api.myfatoorah.com) with the live API key.
"""
import os
import time
from decimal import Decimal

import requests

BASE_URLS = {
    "test": "https://apitest.myfatoorah.com",
    "live": "https://api.myfatoorah.com",
}


class PaymentError(Exception):
    pass


def dashboard() -> dict:
    """What the owner saved in the dashboard (empty outside a request, e.g. in scripts)."""
    try:
        import storedb
        return storedb.get_settings().get("payment") or {}
    except RuntimeError:
        return {}


def mode() -> str:
    m = (dashboard().get("mode") or os.environ.get("PAYMENT_MODE", "mock")).strip().lower()
    return m if m in ("mock", "test", "live") else "mock"


def api_key(m=None) -> str:
    m = m or mode()
    return (dashboard().get(f"key_{m}") or "").strip() or os.environ.get("MYFATOORAH_API_KEY", "").strip()


def forget_methods():
    _methods_cache.update(at=0.0, list=None)


def _call(path: str, payload: dict, m=None) -> dict:
    m = m or mode()
    key = api_key(m)
    if not key:
        raise PaymentError("MYFATOORAH_API_KEY is not set")
    url = os.environ.get("MYFATOORAH_BASE_URL") or BASE_URLS[m]
    try:
        r = requests.post(
            url.rstrip("/") + path,
            json=payload,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=30,
        )
        data = r.json()
    except (requests.RequestException, ValueError) as e:
        raise PaymentError(f"Gateway unreachable: {e}") from e
    if not data.get("IsSuccess"):
        errs = data.get("ValidationErrors") or []
        detail = "; ".join(f"{x.get('Name')}: {x.get('Error')}" for x in errs)
        raise PaymentError(f"{data.get('Message')} {detail}".strip())
    return data["Data"]


# Shown when the gateway can't be asked (and in mock mode). MyFatoorah ids: 1 = KNET, 2 = Visa/Mastercard.
DEFAULT_METHODS = [
    {"id": 1, "name": "KNET", "name_ar": "كي نت", "img": ""},
    {"id": 2, "name": "Visa / Mastercard", "name_ar": "فيزا / ماستركارد", "img": ""},
]
_methods_cache = {"at": 0.0, "list": None}


def methods() -> list:
    """Payment methods enabled on the MyFatoorah account (cached for 10 minutes)."""
    if mode() == "mock":
        return DEFAULT_METHODS
    now = time.time()
    if _methods_cache["list"] and now - _methods_cache["at"] < 600:
        return _methods_cache["list"]
    try:
        data = _call("/v2/InitiatePayment", {"InvoiceAmount": 10, "CurrencyIso": "KWD"})
        found = [{"id": m["PaymentMethodId"],
                  "name": "Visa / Mastercard" if m["PaymentMethodEn"].upper() == "VISA/MASTER" else m["PaymentMethodEn"],
                  "name_ar": m.get("PaymentMethodAr") or m["PaymentMethodEn"],
                  "img": m.get("ImageUrl") or ""}
                 for m in data.get("PaymentMethods", []) if not m.get("IsDirectPayment")]
        if found:
            _methods_cache.update(at=now, list=found)
            return found
    except PaymentError:
        pass
    return _methods_cache["list"] or DEFAULT_METHODS


def check(m) -> int:
    """Try the key of one mode: returns how many payment methods the account has (raises PaymentError)."""
    data = _call("/v2/InitiatePayment", {"InvoiceAmount": 10, "CurrencyIso": "KWD"}, m)
    return len(data.get("PaymentMethods", []))


def create_invoice(order: dict, items: list, base_url: str, method_id: int = 1) -> str:
    """Start a payment with the chosen method and return the bank page to send the customer to."""
    if mode() == "mock":
        return f"{base_url}/mock-pay/{order['public_id']}"

    invoice_items = [
        {"ItemName": i["name"][:100], "Quantity": i["qty"], "UnitPrice": float(i["price"])}
        for i in items
    ]
    if Decimal(order["delivery"]) > 0:
        invoice_items.append({"ItemName": "رسوم التوصيل", "Quantity": 1, "UnitPrice": float(order["delivery"])})

    # ExecutePayment sends the customer straight to the KNET / card page.
    # (SendPayment's invoice links are for sharing invoices and showed a 404 page on this account.)
    data = _call("/v2/ExecutePayment", {
        "PaymentMethodId": int(method_id),
        "CustomerName": order["name"],
        "DisplayCurrencyIso": "KWD",
        "MobileCountryCode": "+965",
        "CustomerMobile": order["phone"],
        "InvoiceValue": float(order["total"]),
        "CallBackUrl": f"{base_url}/payment/callback",
        "ErrorUrl": f"{base_url}/payment/callback",
        "Language": "en" if order.get("lang") == "en" else "ar",
        "CustomerReference": order["public_id"],
        "InvoiceItems": invoice_items,
    })
    return data["PaymentURL"]


def get_status(payment_id: str) -> dict:
    """Ask MyFatoorah for the real status of a payment.

    Returns {"paid": bool, "reference": order public id, "invoice_id": str}.
    Never trust query-string values from the redirect alone.
    """
    data = _call("/v2/GetPaymentStatus", {"Key": payment_id, "KeyType": "PaymentId"})
    return {
        "paid": data.get("InvoiceStatus") == "Paid",
        "reference": data.get("CustomerReference"),
        "invoice_id": str(data.get("InvoiceId", "")),
        "amount": Decimal(str(data.get("InvoiceValue", "0"))),
    }
