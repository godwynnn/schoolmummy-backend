from .config import get_paypal_keys
from rest_framework.response import Response
import requests


def initialize_paypal_payment(amount,package,reference_id,email="",currency="USD"):
    """
    Create a PayPal order for checkout.
    """
    

    paypal_conf = get_paypal_keys()
    client_id = paypal_conf["client_id"]
    secret = paypal_conf["secret"]
    base = paypal_conf["base"]

    # Get access token
    auth_response = requests.post(
        f"{base}/v1/oauth2/token",
        auth=(client_id, secret),
        data={"grant_type": "client_credentials"},
    )

    if auth_response.status_code != 200:
        return "failed", 400

    access_token = auth_response.json()["access_token"]

   

    order_payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": reference_id,
                "amount": {"currency_code": currency, "value": amount},
            }
        ],
    }

    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"}

    order_response = requests.post(
        f"{base}/v2/checkout/orders", json=order_payload, headers=headers
    )

    return order_response.json(), 200