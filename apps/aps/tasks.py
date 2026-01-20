# apps/academy/tasks.py
import calendar
from decimal import Decimal
import threading
from datetime import date, timedelta

from django.utils import timezone
from django.template.loader import render_to_string
from django.core.exceptions import ObjectDoesNotExist

from apps.authentication.models import User
from apps.partners.models import Commission, Partner, Payout, Referral
from apps.utils.email_sender import resend_sendmail
from decouple import config
from paystackapi.paystack import Paystack

from apps.account.models import Plan
from apps.email.models import ScheduledEmail
from apps.email.email_sender import sendmail
from apps.pay.models import Invoice, InvoiceItem
from .threads import TaskRunner
from django.db import transaction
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


# ============================================================
# DATE HELPERS
# ============================================================

def end_of_month(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def start_of_month(d: date) -> date:
    return date(d.year, d.month, 1)


def last_completed_month_end(today: date) -> date:
    return today.replace(day=1) - timedelta(days=1)


# ============================================================
# EMAIL
# ============================================================

def send_invoice_email(invoice: Invoice):
    context = {
        "user": invoice.user,
        "invoice": invoice,
        "invoice_url": f"{settings.HOST_URL}/pay/make-payment/{invoice.id}",
        "year": timezone.now().year,
    }

    message = render_to_string("aps/invoice_created.html", context)
    subject = "Invoice Notification - SchoolMummy"

    threading.Thread(
        target=resend_sendmail,
        args=(subject, [invoice.user.email], message),
        daemon=True,
    ).start()


# ============================================================
# TASK 1: CREATE MONTHLY INVOICE ITEMS (SUBSCRIPTIONS ONLY)
# ============================================================
class CreateMonthlySubscriptionInvoiceItems:
    """
    Creates monthly subscription InvoiceItems only.
    Backward-looking, free-trial aware.
    One item per user per month per plan.
    """

    def __init__(self):
        print("Creating monthly InvoiceItems (subscriptions)")
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        billing_ceiling = last_completed_month_end(today)

        for user in User.objects.all():
            trial_end = user.free_trial_end_date
            billing_start = (
                trial_end + timedelta(days=1)
                if trial_end and trial_end < today
                else user.date_joined.date()
            )

            plans = Plan.objects.filter(user=user).order_by("date_time_added")
            if not plans.exists():
                continue

            for idx, plan in enumerate(plans):
                plan_start = plan.date_time_added.date()
                next_plan_start = (
                    plans[idx + 1].date_time_added.date()
                    if idx + 1 < plans.count()
                    else None
                )

                effective_start = max(plan_start, billing_start)
                effective_end = min(
                    billing_ceiling,
                    next_plan_start - timedelta(days=1) if next_plan_start else billing_ceiling,
                )

                if effective_start > effective_end:
                    continue

                # ---------- FIRST (PARTIAL) MONTH ----------
                first_month_end = end_of_month(effective_start)
                first_period_end = min(first_month_end, effective_end)

                self._create_subscription_item(
                    user=user,
                    plan=plan,
                    start_date=effective_start,
                    expiry_date=first_period_end,
                )

                # ---------- FULL MONTHS ----------
                cursor = start_of_month(first_month_end + timedelta(days=1))
                while cursor <= effective_end:
                    month_start = cursor
                    month_end = end_of_month(cursor)

                    if month_end > effective_end:
                        break

                    self._create_subscription_item(
                        user=user,
                        plan=plan,
                        start_date=month_start,
                        expiry_date=month_end,
                        full_month=True,
                    )

                    cursor = start_of_month(month_end + timedelta(days=1))

    def _create_subscription_item(
        self,
        *,
        user: User,
        plan: Plan,
        start_date,
        expiry_date,
        full_month=False,
    ):
        # Avoid duplicates
        if InvoiceItem.objects.filter(
            user=user,
            item_type="subscription",
            reference_id=str(plan.id),
            start_date=start_date,
            expiry_date=expiry_date,
        ).exists():
            return

        # Calculate amount
        if full_month:
            amount = Decimal(plan.price)
        else:
            days_in_month = calendar.monthrange(start_date.year, start_date.month)[1]
            days_used = (expiry_date - start_date).days + 1
            daily_rate = Decimal(plan.price) / Decimal(days_in_month)
            amount = (daily_rate * Decimal(days_used)).quantize(Decimal("0.01"))

        InvoiceItem.objects.create(
            user=user,
            item_type="subscription",
            reference_id=str(plan.id),
            description=f"{plan.name} subscription ({start_date:%d %b} – {expiry_date:%d %b})",
            amount=amount,
            due_date=expiry_date,
            start_date=start_date,
            expiry_date=expiry_date,
        )

# ============================================================
# TASK 2: CREATE INVOICES ON 2ND OF MONTH (FROM UNPAID ITEMS)
# ============================================================
class CreateInvoicesFromUnpaidItems:
    """
    Runs on the 2nd of every month.
    Creates invoices ONLY if unpaid subscription InvoiceItems exist.
    """

    def __init__(self):
        print("Creating invoices from unpaid InvoiceItems")
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()

        # Only run on the 2nd of the month
        if today.day != 2:
            return

        # Previous month name for invoice purpose
        first_day_of_this_month = today.replace(day=1)
        last_day_of_previous_month = first_day_of_this_month - timedelta(days=1)
        previous_month_name = last_day_of_previous_month.strftime("%B %Y")

        users = User.objects.all()

        for user in users:
            unpaid_items = InvoiceItem.objects.filter(
                user=user,
                is_paid=False,
                invoice__isnull=True,
                item_type="subscription",  # Only subscription items
            )

            if not unpaid_items.exists():
                continue

            with transaction.atomic():
                # Create invoice without start/expiry
                invoice = Invoice.objects.create(
                    user=user,
                    purpose=f"Invoice for {previous_month_name}",
                )

                # Attach unpaid items
                unpaid_items.update(invoice=invoice)

                # Recalculate total
                invoice.recalculate_amount()

                # Send invoice email
                send_invoice_email(invoice)
# ============================================================
# TASK 3: MARK ITEMS PAID WHEN INVOICE IS PAID
# ============================================================

def finalize_invoice_payment(invoice: Invoice):
    with transaction.atomic():
        invoice.items.update(is_paid=True)
        invoice.is_used = True
        invoice.save(update_fields=["is_used"])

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



def generate_commissions():
    today = timezone.now().date()
    one_year_ago = today - timedelta(days=365)

    referrals = Referral.objects.filter(active=True, subscription_start__gte=one_year_ago)

    for referral in referrals:
        # Find all paid invoices after referral activation
        paid_invoices = Invoice.objects.filter(
            user=referral.referred_user,
            paid=True,
            created_at__date__gte=referral.subscription_start
        )

        for invoice in paid_invoices:
            # Avoid duplicate commissions
            if not Commission.objects.filter(referral=referral, invoice=invoice).exists():
                commission_amount = invoice.amount * 0.2
                Commission.objects.create(
                    referral=referral,
                    invoice=invoice,
                    amount=commission_amount
                )
                print(f"Commission of {commission_amount} NGN created for {referral.partner.user.email}")
    today = timezone.now().date()
    one_year_ago = today - timedelta(days=365)

    # Active referrals within 1 year
    referrals = Referral.objects.filter(active=True, subscription_start__gte=one_year_ago)

    for partner in Partner.objects.filter(active=True):
        partner_commissions = []
        for referral in referrals.filter(partner=partner):
            # Only consider paid invoices after referral activation
            paid_invoices = Invoice.objects.filter(
                user=referral.referred_user,
                paid=True,
                created_at__date__gte=referral.subscription_start
            )

            for invoice in paid_invoices:
                # Avoid duplicate commissions
                if not Commission.objects.filter(referral=referral, invoice=invoice).exists():
                    commission_amount = invoice.amount * 0.2
                    commission = Commission.objects.create(
                        referral=referral,
                        invoice=invoice,
                        amount=commission_amount
                    )
                    partner_commissions.append(commission)

        if partner_commissions:
            total_amount = sum(c.amount for c in partner_commissions)
            payout = Payout.objects.create(
                partner=partner,
                total_amount=total_amount
            )
            payout.commissions.set(partner_commissions)
            # Mark commissions as paid
            for c in partner_commissions:
                c.paid = True
                c.save()

            print(f"Created payout of {total_amount} NGN for {partner.user.email}")



def generate_monthly_payouts():
    # Loop over active partners
    for partner in Partner.objects.filter(active=True):
        # Get all unpaid commissions
        unpaid_commissions = Commission.objects.filter(referral__partner=partner, paid=False)

        if unpaid_commissions.exists():
            total_amount = sum(c.amount for c in unpaid_commissions)
            payout = Payout.objects.create(
                partner=partner,
                total_amount=total_amount
            )
            payout.commissions.set(unpaid_commissions)
            # Mark commissions as paid (in payout context, not the partner account yet)
            unpaid_commissions.update(paid=True)
            print(f"Payout of {total_amount} NGN created for {partner.user.email}")
