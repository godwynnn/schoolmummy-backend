from .config import get_paystack_keys
from rest_framework.response import Response
import requests


def initialize_paystack_payment(amount,currency,package,reference_id,email):
    """
    Initialize a Paystack transaction.
    """
    

    public_key, secret_key = get_paystack_keys()

    payload = {"email": email, "amount": int(amount)* 100, "reference": reference_id}

    headers = {
        "Authorization": f"Bearer {secret_key}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        "https://api.paystack.co/transaction/initialize",
        json=payload,
        headers=headers,
    )

    return response.json(), 303



def get_banks(currency='NGN'):
    public_key, secret_key = get_paystack_keys()
    headers = {
        "Authorization": f"Bearer {secret_key}",
        "Content-Type": "application/json",
    }

    response=requests.get(
        f"https://api.paystack.co/bank?currency={currency}",
        headers=headers,
    )
    return response.json(), 303
