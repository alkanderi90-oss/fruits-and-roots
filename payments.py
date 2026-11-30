"""MyFatoorah payment integration (API v2).

Modes (env PAYMENT_MODE):
  mock  – no real gateway; a local fake payment page, for development.
  test  – MyFatoorah sandbox (https://apitest.myfatoorah.com) with a test API key.
  live  – real payments (https://api.myfatoorah.com) with the live API key.
"""
import os
from decimal import Decimal

import requests

BASE_URLS = {
    "test": "https://apitest.myfatoorah.com",
    "live": "https://api.myfatoorah.com",
}


class PaymentError(Exception):
    pass


def mode() -> str:
    m = os.environ.get("PAYMENT_MODE", "mock").strip().lower()
    return m if m in ("mock", "test", "live") else "mock"


def _call(path: str, payload: dict) -> dict:
    key = os.environ.get("MYFATOORAH_API_KEY", "").strip()
    if not key:
        raise PaymentError("MYFATOORAH_API_KEY is not set")
    url = os.environ.get("MYFATOORAH_BASE_URL") or BASE_URLS[mode()]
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


def create_invoice(order: dict, items: list, base_url: str) -> str:
    """Create a payment link and return the URL to send the customer to."""
    if mode() == "mock":
        return f"{base_url}/mock-pay/{order['public_id']}"

    invoice_items = [
        {"ItemName": i["name"][:100], "Quantity": i["qty"], "UnitPrice": float(i["price"])}
        for i in items
    ]
    if Decimal(order["delivery"]) > 0:
        invoice_items.append({"ItemName": "رسوم التوصيل", "Quantity": 1, "UnitPrice": float(order["delivery"])})

    data = _call("/v2/SendPayment", {
        "NotificationOption": "LNK",
        "CustomerName": order["name"],
        "DisplayCurrencyIso": "KWD",
        "MobileCountryCode": "+965",
        "CustomerMobile": order["phone"],
        "InvoiceValue": float(order["total"]),
        "CallBackUrl": f"{base_url}/payment/callback",
        "ErrorUrl": f"{base_url}/payment/callback",
        "Language": "ar",
        "CustomerReference": order["public_id"],
        "InvoiceItems": invoice_items,
    })
    return data["InvoiceURL"]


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
