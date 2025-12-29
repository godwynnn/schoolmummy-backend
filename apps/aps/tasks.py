# apps/academy/tasks.py
import calendar
import threading
from datetime import date, timedelta

from django.utils import timezone
from django.template.loader import render_to_string
from django.core.exceptions import ObjectDoesNotExist

from apps.authentication.models import User
from apps.utils.email_sender import resend_sendmail
from decouple import config
from paystackapi.paystack import Paystack

from apps.account.models import Plan
from apps.email.models import ScheduledEmail
from apps.email.email_sender import sendmail
from apps.pay.models import Invoice
from .threads import TaskRunner


# === PAYSTACK CONFIG ===
ENV = config("ENV", default="dev")

if ENV == "dev":
    PAYSTACK_SECRET_KEY = config("PAYSTACK_TEST_SECRET_KEY")
elif ENV == "prod":
    PAYSTACK_SECRET_KEY = config("PAYSTACK_SECRET_KEY")
else:
    raise ValueError("Invalid ENV value")

paystack = Paystack(secret_key=PAYSTACK_SECRET_KEY)

BLUEMAX_ACADEMY_TEXT = "Bluemax Academy"


from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from datetime import timedelta
import threading

def create_invoice_and_notify(*, user, purpose, amount, start_date, expiry_date):
    invoice = Invoice.objects.create(
        user=user,
        purpose=purpose,
        amount=amount,
        start_date=start_date,
        expiry_date=expiry_date,
    )

    context = {
        "user": user,
        "invoice": invoice,
        "invoice_url": f"{settings.HOST_URL}/pay/make-payment/{invoice.id}",
        "year": timezone.now().year,
    }

    message = render_to_string("aps/invoice_created.html", context)
    subject = "Invoice Notification - SchoolMummy"

    threading.Thread(
        target=resend_sendmail,
        args=(subject, [user.email], message),
        daemon=True,
    ).start()

    return invoice


# === EMAIL TASKS ===

class SendScheduledEmail:
    """Send queued scheduled emails in background."""

    def __init__(self) -> None:
        scheduled_emails = ScheduledEmail.objects.filter(is_completed=False)

        for scheduled_email in scheduled_emails:
            try:
                EmailInvoice.objects.get(
                    scheduled_email=scheduled_email,
                    payment__is_paid=True
                )
                TaskRunner(self.task, scheduled_email=scheduled_email).start()
            except ObjectDoesNotExist:
                continue

    def task(self, scheduled_email: ScheduledEmail = None, **kwargs):
        email = scheduled_email.email

        receiver_emails = [
            e.strip() for e in scheduled_email.other_email_addresses.split(",") if e.strip()
        ]
        pending_ids = [
            int(pk) for pk in scheduled_email.pending_ids.split(",") if pk.strip()
        ]

        if not email.is_personalized:
            message = render_to_string("emails/template.html", {})

            users = User.objects.filter(id__in=pending_ids).values_list("email", flat=True)
            receiver_emails.extend(users)

            threading.Thread(
                target=sendmail,
                args=(receiver_emails[:500], message, message, email.subject),
                daemon=True,
            ).start()

        else:
            if not pending_ids:
                return

            file_name = email.subject.lower().strip().replace(" ", "_")
            template_path = f"ads_email/templates/emails/{file_name}.html"

            with open(template_path, "w", encoding="utf-8") as tpl:
                tpl.write("{% autoescape off %}")
                tpl.write(email.message)
                tpl.write("{% endautoescape %}")

            limit = 500 if ENV == "prod" else 50
            batch_sent = 0

            successful_ids = set(
                scheduled_email.successful_ids_array.split(",")
                if scheduled_email.successful_ids_array
                else []
            )

            for user_id in pending_ids:
                if batch_sent >= limit:
                    break

                if str(user_id) in successful_ids:
                    continue

                try:
                    user = User.objects.get(pk=user_id)
                except User.DoesNotExist:
                    continue

                message = render_to_string(
                    f"emails/{file_name}.html",
                    {"user": user}
                )

                threading.Thread(
                    target=sendmail,
                    args=([user.email], message, message, email.subject),
                    daemon=True,
                ).start()

                batch_sent += 1


# === BILLING TASKS ===

class CreateInvoices:
    """
    Creates invoices for all users based on their plan history and billing cycles.
    Handles partial first month and full subsequent months.
    """

    def __init__(self):
        print("Creating Invoices")
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()

        for user in User.objects.all():
            plan_changes = Plan.objects.filter(user=user).order_by("date_time_added")
            if not plan_changes.exists():
                continue

            # Process each plan
            for i, plan in enumerate(plan_changes):
                plan_start = plan.date_time_added.date()
                next_change_date = (
                    plan_changes[i + 1].date_time_added.date() if i + 1 < plan_changes.count() else None
                )

                # Determine invoice start date
                # First invoice should be from subscription start if no invoice exists
                first_month_start = plan_start
                first_month_end = date(plan_start.year, plan_start.month, calendar.monthrange(plan_start.year, plan_start.month)[1])

                existing_invoice = Invoice.objects.filter(
                    user=user,
                    start_date__lte=first_month_end,
                    expiry_date__gte=first_month_start
                ).exists()

                if not existing_invoice:
                    # Compute prorated amount
                    days_in_month = (first_month_end - date(plan_start.year, plan_start.month, 1)).days + 1
                    days_used = (first_month_end - plan_start).days + 1
                    daily_rate = plan.price / days_in_month
                    amount = round(daily_rate * days_used, 2)

                    create_invoice_and_notify(
                        user=user,
                        purpose=f"{first_month_start.strftime('%d %b %Y')} – {first_month_end.strftime('%d %b %Y')} | {plan.name}",
                        amount=amount,
                        start_date=first_month_start,
                        expiry_date=first_month_end,
                    )

                # Now create invoices for full months after the first month
                current_year = first_month_end.year
                current_month = first_month_end.month

                while True:
                    # move to next month
                    if current_month == 12:
                        current_month = 1
                        current_year += 1
                    else:
                        current_month += 1

                    # Don't go beyond last completed month
                    if date(current_year, current_month, 1) >= today.replace(day=1):
                        break

                    month_start = date(current_year, current_month, 1)
                    last_day = calendar.monthrange(current_year, current_month)[1]
                    month_end = date(current_year, current_month, last_day)

                    # Check if invoice exists
                    if Invoice.objects.filter(user=user, start_date=month_start, expiry_date=month_end).exists():
                        continue

                    # Compute amount for full month
                    amount = round(plan.price, 2)  # full month

                    create_invoice_and_notify(
                        user=user,
                        purpose=f"{month_start.strftime('%d %b %Y')} – {month_end.strftime('%d %b %Y')} | {plan.name}",
                        amount=amount,
                        start_date=month_start,
                        expiry_date=month_end,
                    )

                    # Stop if next_change_date exists and we reach that month
                    if next_change_date and month_end >= next_change_date - timedelta(days=1):
                        break



def update_user_subscription_status():
    """Deactivate expired invoices."""
    print('Updating Subscriptions')
    today = timezone.now().date()

    expired_invoices = Invoice.objects.filter(
        expiry_date__lt=today,
        is_active=True
    )

    for invoice in expired_invoices:
        invoice.is_active = False
        invoice.is_expired = True
        invoice.save(update_fields=["is_active", "is_expired"])
