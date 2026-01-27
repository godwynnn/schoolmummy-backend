# apps/payments/services/paystack.py

import requests
from apps.pay.models import Transfers
from paystackapi.transfer import Transfer

from paystackapi.transfer import Transfer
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




def verify_transfer(transfer: Transfers) -> bool:
    """
    Verifies a Paystack transfer and updates Transfers model.
    Transfers is the source of truth.
    """
    if not transfer.transfer_code or transfer.is_approved:
        return False

    try:
        response = Transfer.verify(
            transfer_code=transfer.transfer_code
        )

        if not response.get("status"):
            return False

        data = response["data"]

        transfer.status = data.get("status", transfer.status)

        if data["status"] == "success":
            transfer.is_approved = True

        transfer.save(
            update_fields=["status", "is_approved"]
        )
        return transfer.is_approved

    except Exception:
        return False


def verify_payout_transfer(payout):
    """
    Verifies a Paystack transfer and marks payout as paid if successful.
    Safe to call multiple times (idempotent).
    """
    print("Verifying payments")
    if not payout.transfer_code or payout.paid:
        return False

    try:
        response = Transfer.verify(
            transfer_code=payout.transfer_code
        )

        if (
            response.get("status") is True
            and response["data"]["status"] == "success"
        ):
            payout.paid = True
            payout.save(update_fields=["paid"])
            return True

    except Exception:
        # SDK raises generic Exception
        pass

    return False