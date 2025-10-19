import requests
import stripe
from decouple import config

from apps.pay.config import get_flutterwave_keys, get_paypal_keys, get_paystack_keys, get_stripe_key

# Existing helpers
ENV = config("ENV", default="dev")

# ==========================================
# ✅ VERIFY PAYSTACK TRANSACTION
# ==========================================
def verify_paystack_transaction(reference):
    """
    Verify a Paystack transaction by its reference.
    Returns the full JSON response or None on failure.
    """
    _, secret_key = get_paystack_keys()
    url = f"https://api.paystack.co/transaction/verify/{reference}"
    headers = {"Authorization": f"Bearer {secret_key}"}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
    except requests.RequestException:
        pass
    return None


# ==========================================
# ✅ VERIFY STRIPE PAYMENT INTENT
# ==========================================
def verify_stripe_payment_intent(payment_intent_id):
    """
    Verify a Stripe PaymentIntent by its ID.
    Returns the intent object or None on failure.
    """
    stripe.api_key = get_stripe_key()
    try:
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        return intent
    except stripe.error.StripeError:
        return None


# ==========================================
# ✅ VERIFY PAYPAL PAYMENT
# ==========================================
def verify_paypal_payment(order_id):
    """
    Verify a PayPal order payment using REST API.
    Returns the PayPal order details (JSON) or None on failure.
    """
    keys = get_paypal_keys()
    auth_url = f"{keys['base']}/v1/oauth2/token"
    order_url = f"{keys['base']}/v2/checkout/orders/{order_id}"

    try:
        # Step 1: Get access token
        auth_resp = requests.post(
            auth_url,
            data={"grant_type": "client_credentials"},
            auth=(keys["client_id"], keys["secret"]),
            timeout=10,
        )
        if auth_resp.status_code != 200:
            return None

        access_token = auth_resp.json().get("access_token")
        headers = {"Authorization": f"Bearer {access_token}"}

        # Step 2: Retrieve order
        order_resp = requests.get(order_url, headers=headers, timeout=10)
        if order_resp.status_code == 200:
            return order_resp.json()
    except requests.RequestException:
        pass

    return None



def verify_flutterwave_transaction(transaction_id):
    """
    Verifies a Flutterwave transaction using its transaction ID.
    Returns a tuple (success: bool, data: dict or str)
    """
    keys = get_flutterwave_keys()
    url = f"{keys['base']}/transactions/{transaction_id}/verify"

    headers = {
        "Authorization": f"Bearer {keys['secret_key']}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        res_data = response.json()

        if res_data.get("status") == "success" and res_data.get("data", {}).get("status") == "successful":
            return True, res_data["data"]

        return False, res_data.get("message", "Transaction not successful")

    except requests.RequestException as e:
        return False, str(e)