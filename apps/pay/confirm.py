from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Payment, PaymentAttempt, MonthlySubscription
from .verify import (
    verify_paystack_transaction,
    verify_stripe_payment_intent,
    verify_paypal_payment,
    verify_flutterwave_transaction,
)


# ---------------------------
# BASE CONFIRM VIEW
# ---------------------------
class BasePaymentConfirmView(APIView):
    """Base class for confirming payments across processors."""

    processor = None
    verify_func = None
    id_field = None  # key name in request body
    success_check = None  # function that checks if verified data indicates success

    def post(self, request):
        payment_id = request.data.get(self.id_field)
        if not payment_id:
            return Response(
                {"error": f"{self.id_field} is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        attempt = get_object_or_404(PaymentAttempt, reference=payment_id)
        verify_result = self.verify_func(payment_id)

        if verify_result["status"] == "success" and self.success_check(verify_result["data"]):
            processor_payment_id = (
                verify_result["data"].get("id")
                or verify_result["data"].get("transaction_id")
                or payment_id
            )

            # Update attempt
            attempt.status = "success"
            attempt.is_successful = True
            attempt.processor_payment_id = processor_payment_id
            attempt.save(update_fields=["status", "is_successful", "processor_payment_id"])

            # Create or update Payment
            payment, _ = Payment.objects.get_or_create(
                reference=attempt.reference,
                defaults={
                    "user": attempt.user,
                    "amount": attempt.amount,
                    "processor": self.processor,
                    "status": "success",
                    "is_paid": True,
                    "date_time_paid": datetime.now(),
                },
            )
            payment.mark_as_paid(processor_id=processor_payment_id)

            # Link to subscriptions
            subs = MonthlySubscription.objects.filter(payment_attempts=attempt)
            for sub in subs:
                sub.payment = payment
                sub.start_date = datetime.now().date()
                sub.expiry_date = sub.start_date + timedelta(days=30)
                sub.save()

            return Response(
                {"message": f"{self.processor.capitalize()} payment verified successfully", "status": "success"},
                status=status.HTTP_200_OK,
            )

        # Mark failed
        attempt.status = "failed"
        attempt.is_successful = False
        attempt.save(update_fields=["status", "is_successful"])
        return Response({"error": verify_result["message"]}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------
# PAYSTACK CONFIRM VIEW
# ---------------------------
class PaystackConfirmView(BasePaymentConfirmView):
    processor = "paystack"
    verify_func = verify_paystack_transaction
    id_field = "reference"
    success_check = staticmethod(lambda data: data.get("status") == "success")


# ---------------------------
# STRIPE CONFIRM VIEW
# ---------------------------
class StripeConfirmView(BasePaymentConfirmView):
    processor = "stripe"
    verify_func = verify_stripe_payment_intent
    id_field = "payment_intent_id"
    success_check = staticmethod(lambda data: data.get("status") == "succeeded")


# ---------------------------
# PAYPAL CONFIRM VIEW
# ---------------------------
class PayPalConfirmView(BasePaymentConfirmView):
    processor = "paypal"
    verify_func = verify_paypal_payment
    id_field = "order_id"
    success_check = staticmethod(lambda data: data.get("status") == "COMPLETED")


# ---------------------------
# FLUTTERWAVE CONFIRM VIEW
# ---------------------------
class FlutterwaveConfirmView(BasePaymentConfirmView):
    processor = "flutterwave"
    verify_func = verify_flutterwave_transaction
    id_field = "transaction_id"
    success_check = staticmethod(lambda data: data.get("status") == "successful")
