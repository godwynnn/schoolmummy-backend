import requests, stripe
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Payment, PaymentAttempt
from .config import (
    get_paystack_keys,
    get_stripe_key,
    get_paypal_keys,
    get_flutterwave_keys,
)

# ───────────────────────────────
# 🧩 BASE INITIALIZER
# ───────────────────────────────

class BaseInitializePaymentView(APIView):
    """
    Base class for initializing payment across gateways.
    Handles reference validation and payment attempt logging.
    """
    permission_classes = [IsAuthenticated]
    processor_name = None  # e.g. 'paystack', 'stripe', 'paypal', 'flutterwave'

    def validate_payment(self, reference, amount):
        if not reference or not amount:
            return None, Response({"error": "Reference and amount are required"}, status=400)

        payment = Payment.objects.filter(reference=reference).first()
        if not payment or payment.status != "pending":
            return None, Response({"error": "Invalid or expired payment reference"}, status=400)

        return payment, None

    def log_attempt(self, payment):
        PaymentAttempt.objects.create(payment=payment, processor=self.processor_name, status="initialized")

# ───────────────────────────────
# 🟧 PAYSTACK
# ───────────────────────────────

class InitializePaystackPayment(BaseInitializePaymentView):
    processor_name = "paystack"

    def post(self, request):
        email = request.user.email
        reference = request.data.get("reference")
        amount = request.data.get("amount")

        payment, error = self.validate_payment(reference, amount)
        if error:
            return error

        public_key, secret_key = get_paystack_keys()
        url = "https://api.paystack.co/transaction/initialize"
        headers = {"Authorization": f"Bearer {secret_key}", "Content-Type": "application/json"}
        payload = {"email": email, "amount": int(amount) * 100, "reference": reference}

        response = requests.post(url, json=payload, headers=headers)
        data = response.json()

        self.log_attempt(payment)

        if response.status_code == 200 and data.get("status"):
            return Response({
                "status": "success",
                "public_key": public_key,
                "authorization_url": data["data"]["authorization_url"],
                "reference": reference,
            })
        return Response({"status": "failed", "error": data}, status=400)


# ───────────────────────────────
# 💠 STRIPE
# ───────────────────────────────

class InitializeStripePayment(BaseInitializePaymentView):
    processor_name = "stripe"

    def post(self, request):
        amount = request.data.get("amount")
        reference = request.data.get("reference")
        currency = request.data.get("currency", "usd")

        payment, error = self.validate_payment(reference, amount)
        if error:
            return error

        stripe.api_key = get_stripe_key()

        try:
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[{
                    "price_data": {
                        "currency": currency,
                        "product_data": {"name": "Monthly Subscription"},
                        "unit_amount": int(amount) * 100,
                    },
                    "quantity": 1,
                }],
                mode="payment",
                metadata={"reference": reference},
                success_url=request.build_absolute_uri("/pay/success"),
                cancel_url=request.build_absolute_uri("/pay/cancel"),
            )

            self.log_attempt(payment)

            return Response({
                "status": "success",
                "session_id": session.id,
                "checkout_url": session.url,
                "reference": reference,
            })
        except Exception as e:
            return Response({"error": str(e)}, status=400)


# ───────────────────────────────
# 💲 PAYPAL
# ───────────────────────────────

class InitializePaypalPayment(BaseInitializePaymentView):
    processor_name = "paypal"

    def get_access_token(self):
        creds = get_paypal_keys()
        token_url = f"{creds['base']}/v1/oauth2/token"
        auth = (creds["client_id"], creds["secret"])
        data = {"grant_type": "client_credentials"}
        response = requests.post(token_url, auth=auth, data=data)
        response.raise_for_status()
        return response.json().get("access_token")

    def post(self, request):
        amount = request.data.get("amount")
        reference = request.data.get("reference")
        currency = request.data.get("currency", "USD")

        payment, error = self.validate_payment(reference, amount)
        if error:
            return error

        creds = get_paypal_keys()
        token = self.get_access_token()

        url = f"{creds['base']}/v2/checkout/orders"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
        payload = {
            "intent": "CAPTURE",
            "purchase_units": [
                {
                    "reference_id": reference,
                    "amount": {"currency_code": currency, "value": str(amount)},
                }
            ],
        }

        response = requests.post(url, json=payload, headers=headers)
        data = response.json()
        self.log_attempt(payment)

        if "id" in data:
            return Response({
                "status": "success",
                "order_id": data["id"],
                "approve_link": next(
                    (link["href"] for link in data["links"] if link["rel"] == "approve"), None
                ),
                "reference": reference,
            })
        return Response({"status": "failed", "error": data}, status=400)


# ───────────────────────────────
# 🦋 FLUTTERWAVE
# ───────────────────────────────

class InitializeFlutterwavePayment(BaseInitializePaymentView):
    processor_name = "flutterwave"

    def post(self, request):
        email = request.user.email
        amount = request.data.get("amount")
        reference = request.data.get("reference")
        currency = request.data.get("currency", "NGN")

        payment, error = self.validate_payment(reference, amount)
        if error:
            return error

        public_key, secret_key = get_flutterwave_keys()
        url = "https://api.flutterwave.com/v3/payments"
        headers = {
            "Authorization": f"Bearer {secret_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "tx_ref": reference,
            "amount": str(amount),
            "currency": currency,
            "redirect_url": request.build_absolute_uri("/pay/success"),
            "customer": {"email": email},
            "customizations": {
                "title": "Monthly Subscription",
                "description": "Subscription Payment",
            },
        }

        response = requests.post(url, json=payload, headers=headers)
        data = response.json()
        self.log_attempt(payment)

        if response.status_code == 200 and data.get("status") == "success":
            return Response({
                "status": "success",
                "public_key": public_key,
                "payment_link": data["data"]["link"],
                "reference": reference,
            })
        return Response({"status": "failed", "error": data}, status=400)
