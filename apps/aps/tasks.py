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

from django.conf import settings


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


def end_of_month(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def start_of_month(d: date) -> date:
    return date(d.year, d.month, 1)


def last_completed_month_end(today: date) -> date:
    first_of_this_month = today.replace(day=1)
    return first_of_this_month - timedelta(days=1)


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
    Creates invoices strictly for USED periods only.
    Billing is backward-looking and never generates future invoices.
    """

    def __init__(self):
        print("Creating Invoices (Backward Billing)")
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        billing_ceiling = last_completed_month_end(today)

        for user in User.objects.all():
            plans = (
                Plan.objects
                .filter(user=user)
                .order_by("date_time_added")
            )

            if not plans.exists():
                continue

            for idx, plan in enumerate(plans):
                plan_start = plan.date_time_added.date()

                next_plan_start = (
                    plans[idx + 1].date_time_added.date()
                    if idx + 1 < plans.count()
                    else None
                )

                plan_end = min(
                    billing_ceiling,
                    next_plan_start - timedelta(days=1)
                    if next_plan_start else billing_ceiling
                )

                if plan_start > plan_end:
                    continue

                # ---- FIRST (PARTIAL) MONTH ----
                first_month_end = end_of_month(plan_start)
                first_invoice_end = min(first_month_end, plan_end)

                if not Invoice.objects.filter(
                    user=user,
                    start_date=plan_start,
                    expiry_date=first_invoice_end,
                ).exists():

                    days_in_month = calendar.monthrange(
                        plan_start.year,
                        plan_start.month
                    )[1]

                    days_used = (first_invoice_end - plan_start).days + 1
                    daily_rate = plan.price / days_in_month
                    amount = round(daily_rate * days_used, 2)

                    create_invoice_and_notify(
                        user=user,
                        purpose=f"{plan_start:%d %b %Y} – {first_invoice_end:%d %b %Y} | {plan.name}",
                        amount=amount,
                        start_date=plan_start,
                        expiry_date=first_invoice_end,
                    )

                # ---- FULL MONTHS ----
                cursor = start_of_month(first_month_end + timedelta(days=1))

                while cursor <= plan_end:
                    month_start = cursor
                    month_end = end_of_month(cursor)

                    if month_end > plan_end:
                        break

                    if not Invoice.objects.filter(
                        user=user,
                        start_date=month_start,
                        expiry_date=month_end,
                    ).exists():

                        create_invoice_and_notify(
                            user=user,
                            purpose=f"{month_start:%d %b %Y} – {month_end:%d %b %Y} | {plan.name}",
                            amount=round(plan.price, 2),
                            start_date=month_start,
                            expiry_date=month_end,
                        )

                    cursor = start_of_month(month_end + timedelta(days=1))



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


def send_invoice_reminder(invoice):
    context = {
        "user": invoice.user,
        "invoice": invoice,
        "invoice_url": f"{settings.HOST_URL}/pay/make-payment/{invoice.id}",
        "year": timezone.now().year,
    }

    message = render_to_string("aps/invoice_reminder.html", context)
    subject = "Payment Reminder - SchoolMummy"

    threading.Thread(
        target=resend_sendmail,
        args=(subject, [invoice.user.email], message),
        daemon=True,
    ).start()


def send_unpaid_invoice_reminders():
    """
    Sends reminder emails for unpaid invoices older than 7 days.
    Ensures no invoice is missed even if the scheduler was down.
    """
    print("Sending unpaid invoice reminders...")
    today = timezone.now().date()
    reminder_threshold = today - timedelta(days=7)

    # Get all unpaid invoices older than 7 days that haven't been reminded yet
    invoices = Invoice.objects.filter(
        payment__is_paid=False,
        is_reminder_sent=False,
        date_time_added__date__lte=reminder_threshold,
    )

    for invoice in invoices:
        send_invoice_reminder(invoice)
        invoice.is_reminder_sent = True
        invoice.save(update_fields=["is_reminder_sent"])


    

def send_welcome_email(user):
    context = {
        "user": user,
        "welcome_url": f"{settings.HOST_URL}/welcome",
        "year": timezone.now().year,
    }

    message = render_to_string("aps/welcome.html", context)
    subject = "Welcome to SchoolMummy"

    threading.Thread(
        target=resend_sendmail,
        args=(subject, [user.email], message),
        daemon=True,
    ).start()


def send_welcome_emails():
    """
    Sends welcome emails to users who have not yet received it.
    Runs safely every 4 minutes without duplicating emails.
    """
    print("Sending welcome emails...")

    users = User.objects.filter(
        is_active=True
    )
    for user in users:
        # Defensive check in case of race condition
        emails_received = user.emails_received or []
        if "welcome" in emails_received:
            continue

        send_welcome_email(user)

        # Update tracking field
        user.emails_received = emails_received + ["welcome"]
        user.save(update_fields=["emails_received"])
