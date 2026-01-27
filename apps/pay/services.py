# apps/payments/services/paystack.py

import requests

from apps.pay.config import get_paystack_keys

PAYSTACK_BASE_URL = "https://api.paystack.co"


def create_transfer_recipient(*, name, account_number, bank_code):
    url = f"{PAYSTACK_BASE_URL}/transferrecipient"

    keys = get_paystack_keys()
    secret_key = keys["secret_key"]
    headers = {"Authorization": f"Bearer {secret_key}"}
    payload = {
        "type": "nuban",
        "name": name,
        "account_number": account_number,
        "bank_code": bank_code,
        "currency": "NGN",
    }

    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()

    data = response.json()
    if not data.get("status"):
        raise ValueError(data.get("message"))

    return data["data"]["recipient_code"]
