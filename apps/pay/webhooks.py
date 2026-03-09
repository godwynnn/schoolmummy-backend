import hmac
import hashlib

from django.conf import settings
from django.http import HttpResponse
import json
import logging
from datetime import timedelta, datetime
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from apps.partners.models import Payout, PayoutAttempt
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.views import View
from .models import Payment, PaymentAttempt, Invoice, PaymentWebhookLog, Transfers
from django.http import JsonResponse
from apps.pay.models import Transaction,Wallets


logger = logging.getLogger(__name__)





def handle_transfer_failed(data):
    transfer_code = data.get("transfer_code")

    if not transfer_code:
        return

    try:
        transfer = Transfers.objects.get(
            transfer_code=transfer_code,
            is_deleted=False,
        )
    except Transfers.DoesNotExist:
        return

    transfer.status = data.get("status", "failed")
    transfer.delete_reason = data.get("reason", "")
    transfer.save(update_fields=["status", "delete_reason"])



def handle_transfer_success(data):
    """
    Paystack webhook: transfer.success
    Transfers is the single source of truth.
    """
    transfer_code = data.get("transfer_code")
    reference = data.get("reference")

    if not transfer_code:
        return

    try:
        transfer = Transfers.objects.select_for_update().get(
            transfer_code=transfer_code,
            is_deleted=False,
        )
    except Transfers.DoesNotExist:
        return

    # Idempotency: webhook may fire multiple times
    if transfer.is_approved:
        return

    transfer.status = data.get("status", "success")
    transfer.is_approved = True
    transfer.save(update_fields=["status", "is_approved"])



def handle_transfer_failed(data):
    reference = data.get("reference")

    try:
        payout = Payout.objects.get(reference=reference, paid=False)
    except Payout.DoesNotExist:
        return

    PayoutAttempt.objects.create(
        payout=payout,
        attempt_number=payout.attempts.count() + 1,
        status="failed",
        response_payload=data,
        error_message=data.get("message"),
    )


def verify_paystack_signature(request):
    signature = request.headers.get("x-paystack-signature")
    if not signature:
        return False

    computed = hmac.new(
        key=settings.PAYSTACK_SECRET_KEY.encode(),
        msg=request.body,
        digestmod=hashlib.sha512
    ).hexdigest()

    return hmac.compare_digest(computed, signature)

# ---------------------------------------------------------------------
# LOGGING HELPER
# ---------------------------------------------------------------------
def log_webhook_event(processor, event_type, payload, reference=None, status_code=200, processed=False):
    """Save all webhook payloads for auditing."""
    try:
        PaymentWebhookLog.objects.create(
            processor=processor,
            event_type=event_type or "unknown",
            raw_payload=payload,
            reference=reference or "",
            status_code=status_code,
            processed=processed,
        )
        logger.info(f"[{processor}] Webhook event logged for ref={reference}, type={event_type}")
    except Exception as e:
        logger.error(f"[{processor}] Failed to log webhook event: {e}")


# ---------------------------------------------------------------------
# CORE PAYMENT SUCCESS HANDLER
# ---------------------------------------------------------------------
def handle_successful_payment(reference, processor_name=None, data=None):
    """
    Handles all successful payment confirmations across processors.
    Updates payment, creates/updates PaymentAttempt, and links invoices.
    """
    try:
        payment = Payment.objects.get(reference=reference)
    except Payment.DoesNotExist:
        logger.warning(f"[{processor_name}] Payment with reference {reference} not found.")
        return

    payment.status = "success"
    payment.processor = processor_name or payment.processor
    payment.is_paid = True
    payment.date_time_paid = datetime.now()
    payment.save(update_fields=["status", "processor", "is_paid", "date_time_paid"])
    logger.info(f"[{processor_name}] Payment {reference} marked successful.")

    # --- PaymentAttempt ---
    attempt, created = PaymentAttempt.objects.get_or_create(
        reference=reference,
        defaults={
            "user": payment.user,
            "processor": processor_name or payment.processor,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": "success",
            "is_successful": True,
        },
    )
    if not created:
        attempt.status = "success"
        attempt.is_successful = True
        attempt.processor = processor_name or attempt.processor
        attempt.updated_at = datetime.now()
        attempt.save(update_fields=["status", "is_successful", "processor", "updated_at"])
    logger.info(f"[{processor_name}] PaymentAttempt updated/created for {reference}.")

    # --- Link to Invoice(s) ---
    linked_invoices = Invoice.objects.filter(payment=payment)
    for invoice in linked_invoices:
        invoice.payment_attempts.add(attempt)
        invoice.is_active = True
        invoice.is_expired = False
        invoice.start_date = invoice.start_date or payment.date_time_paid.date()
        invoice.expiry_date = invoice.expiry_date or (invoice.start_date + timedelta(days=30))
        invoice.save(update_fields=["is_active", "is_expired", "start_date", "expiry_date"])
        logger.info(f"[{processor_name}] Invoice {invoice.id} activated for user {invoice.user_id}.")


# ---------------------------------------------------------------------
# BASE WEBHOOK VIEW
# ---------------------------------------------------------------------
class BaseWebhookView(APIView):
    """
    Base webhook handler for payment processors.
    Handles SUCCESSFUL CUSTOMER PAYMENTS only.
    """

    processor_name = None
    payment_success_events = []

    def parse_json_payload(self, request):
        try:
            return json.loads(request.body.decode("utf-8"))
        except ValueError:
            log_webhook_event(
                self.processor_name,
                "invalid_json",
                request.body,
                status_code=400,
            )
            return None

    def handle_successful_payment_event(self, event_type, payload, reference):
        """
        Finalizes a successful customer payment:
        - marks Payment successful
        - updates PaymentAttempt
        - activates related Invoice(s)
        """
        log_webhook_event(
            self.processor_name,
            event_type,
            payload,
            reference,
            processed=False,
        )

        handle_successful_payment(
            reference=reference,
            processor_name=self.processor_name,
            data=payload,
        )

        log_webhook_event(
            self.processor_name,
            event_type,
            payload,
            reference,
            processed=True,
        )

        return Response({"status": "ok"}, status=status.HTTP_200_OK)

# ---------------------------------------------------------------------
# PAYSTACK WEBHOOK
# ---------------------------------------------------------------------
@method_decorator(csrf_exempt, name="dispatch")
class PaystackWebhookView(BaseWebhookView):
    processor_name = "Paystack"

    payment_success_events = ["charge.success"]

    transfer_success_events = ["transfer.success"]
    transfer_failure_events = ["transfer.failed", "transfer.reversed"]

    def post(self, request):
        if not verify_paystack_signature(request):
            return Response({"error": "Invalid signature"}, status=401)

        payload = self.parse_json_payload(request)
        if not payload:
            return Response({"error": "Invalid payload"}, status=400)

        event_type = payload.get("event")
        data = payload.get("data", {})

        reference = data.get("reference") or data.get("transfer_code")

        # -------------------------
        # CUSTOMER PAYMENTS
        # -------------------------
        if (
            event_type in self.payment_success_events
            and data.get("status") == "success"
            and reference
        ):
            return self.handle_successful_payment_event(
                event_type=event_type,
                payload=payload,
                reference=reference,
            )

        # -------------------------
        # PARTNER TRANSFERS
        # -------------------------
        if event_type in self.transfer_success_events:
            handle_transfer_success(data)
            log_webhook_event(
                self.processor_name,
                event_type,
                payload,
                reference,
                processed=True,
            )
            return Response({"status": "ok"}, status=200)

        if event_type in self.transfer_failure_events:
            handle_transfer_failed(data)
            log_webhook_event(
                self.processor_name,
                event_type,
                payload,
                reference,
                processed=True,
            )
            return Response({"status": "ok"}, status=200)

        # -------------------------
        # IGNORED EVENTS
        # -------------------------
        log_webhook_event(
            self.processor_name,
            event_type or "unknown",
            payload,
            reference,
            processed=False,
        )

        return Response({"status": "ignored"}, status=200)


# ---------------------------------------------------------------------
# FLUTTERWAVE WEBHOOK
# ---------------------------------------------------------------------
@method_decorator(csrf_exempt, name="dispatch")
# class FlutterwaveWebhookView(BaseWebhookView):
#     processor_name = "Flutterwave"
#     # success_event_types = ["charge.completed"]

#     def post(self, request):
#         payload = self.parse_json_payload(request)
#         print(payload)
#         if not payload:
#             return Response({"error": "Invalid payload"}, status=status.HTTP_400_BAD_REQUEST)

#         event_type = payload.get("event")
#         data = payload.get("data", {})
#         reference = data.get("tx_ref")
#         print(payload)
#         print(event_type)

#         # ✅ Flutterwave’s actual success event is “charge.completed” + status == “successful”
#         if event_type == "charge.completed" and data.get("status") == "successful":
#             return self.handle_event(event_type, payload, reference)

#         log_webhook_event(self.processor_name, event_type or "unknown", payload, reference, processed=False)
#         return Response({"status": "ignored"}, status=status.HTTP_200_OK)


@method_decorator(csrf_exempt, name="dispatch")
class FlutterwaveWebhookView(APIView):

    def post(self, request, *args, **kwargs):

        # 1️⃣ Verify Flutterwave signature
        print('headers ', request.headers)
        signature = request.headers.get("Verif-Hash")
        

        if signature != '1234567':
            print('failed')
            return JsonResponse({"error": "Invalid signature"}, status=401)

        
        # 2️⃣ Parse JSON payload
        try:
            # 1️⃣ Use request.data instead of request.body
             payload = request.data
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        event = payload.get("event")
        data = payload.get("data", {})

        tx_ref = data.get("tx_ref")
        # status = data.get("status")

        print("Flutterwave Webhook Event:", event)
        print("Payload:", payload)

        # 3️⃣ Process successful charge
       # 4️⃣ Example: handle events
        if event == "charge.completed" and data.get("status") == "successful":
            print("Payment successful:", tx_ref)

        elif event == "transfer.completed":
            print("Transfer successful:", data.get("reference"))
            transaction=Transaction.objects.get(id=data.get("reference"))
            if transaction.status != 'completed':
                transaction.status='completed'
                transaction.save()
                

        elif event == "transfer.failed":
            print("Transfer failed:", data.get("reference"))
            transaction=Transaction.objects.get(id=data.get("reference"))
            if transaction.status != 'failed':
                transaction.status='failed'
                transaction.save()
                wallet=Wallets.objects.get(user=transaction.user)
                wallet.balance+=transaction.amount
                wallet.save()
                
            


        return JsonResponse({"status": "ok"}, status=200)

# @csrf_exempt
# def paystack_webhook(request):
#     if not verify_paystack_signature(request):
#         return HttpResponse(status=401)

#     payload = json.loads(request.body)
#     event = payload.get("event")
#     data = payload.get("data", {})

#     if event == "transfer.success":
#         handle_transfer_success(data)

#     elif event == "transfer.failed":
#         handle_transfer_failed(data)

#     return HttpResponse(status=200)
