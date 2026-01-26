# apps/academy/tasks.py
import calendar
from decimal import Decimal
import threading
from datetime import date, timedelta
import requests
from django.utils import timezone
from django.template.loader import render_to_string
from apps.academy.models import Campus, School
from apps.authentication.models import User
from apps.parents.models import ParentChild
from apps.partners.models import Commission, Partner, Payout, PayoutAttempt, Referral
from apps.pay.config import get_paystack_keys
from apps.utils.email_sender import resend_sendmail
from decouple import config
from paystackapi.paystack import Paystack
from django.db.models import Sum
from apps.account.models import Plan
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


def calculate_prorated_amount(price, start_date, end_date):
    days_in_month = calendar.monthrange(start_date.year, start_date.month)[1]
    days_used = (end_date - start_date).days + 1
    daily_rate = Decimal(price) / Decimal(days_in_month)
    return (daily_rate * Decimal(days_used)).quantize(Decimal("0.01"))


def create_subscription_invoice_item(
    *,
    user,
    plan,
    billing_subject_type,
    billing_subject,
    start_date,
    expiry_date,
    description,
    full_month=False,
):
    """
    Idempotent creator for subscription InvoiceItems.
    Safe to call multiple times.
    """

    if InvoiceItem.objects.filter(
        user=user,
        item_type="subscription",
        billing_subject_type=billing_subject_type,
        billing_subject_id=billing_subject.id,
        start_date=start_date,
        expiry_date=expiry_date,
    ).exists():
        return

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
        billing_subject_type=billing_subject_type,
        billing_subject_id=billing_subject.id,
        description=description,
        amount=amount,
        due_date=expiry_date,
        start_date=start_date,
        expiry_date=expiry_date,
    )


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


def resolve_billing_subjects(school, period_start):
    """
    Determines what entities should be billed for a school
    based on structure at the START of the billing period.
    """
    campuses = Campus.objects.filter(
        school=school,
        created_at__lte=period_start
    )

    if campuses.exists():
        return [("campus", campus) for campus in campuses]

    return [("school", school)]



class BaseSubscriptionBillingTask:
    """Base class for subscription invoice item tasks."""
    def _get_subject_name(self, subject_type, subject):
        if subject_type == "user":
            return subject.get_full_name()
        elif subject_type == "child":
            return subject.get_full_name() if isinstance(subject, User) else subject.child.get_full_name()
        else:  # "school" or "campus"
            return getattr(subject, "name", str(subject))
    
    def _get_billing_period(self, plan, next_plan, billing_start, billing_ceiling):
        """Calculate effective start and end for this plan period."""
        plan_start = max(plan.date_time_added.date(), billing_start)
        plan_end = (next_plan.date_time_added.date() - timedelta(days=1)) if next_plan else billing_ceiling
        if plan_start > plan_end:
            return None, None
        return plan_start, plan_end

    def _bill_period(self, user, plan, start_date, end_date, subjects, full_month_first=False):
        """Create invoice items for all subjects in the period."""
        if not subjects:
            return

        first_month_end = end_of_month(start_date)
        first_period_end = min(first_month_end, end_date)

        for subject_type, subject in subjects:
            # Only check created_at for subjects that have it
            if subject_type != "user" and subject.created_at.date() > first_period_end:
                continue
            effective_start = start_date
            if subject_type != "user":
                effective_start = max(start_date, subject.created_at.date())
            if effective_start > first_period_end:
                continue
            create_subscription_invoice_item(
                user=user,
                plan=plan,
                billing_subject_type=subject_type,
                billing_subject=subject,
                start_date=effective_start,
                expiry_date=first_period_end,
                full_month=full_month_first,
                description=f"{self._get_subject_name(subject_type, subject)} - {plan.name} subscription ({effective_start:%d %b} – {first_period_end:%d %b})"
            )

        # Full months
        cursor = start_of_month(first_month_end + timedelta(days=1))
        while cursor <= end_date:
            month_end = min(end_of_month(cursor), end_date)
            for subject_type, subject in subjects:
                if subject_type != "user" and subject.created_at.date() > month_end:
                    continue
                effective_start = cursor
                if subject_type != "user":
                    effective_start = max(cursor, subject.created_at.date())
                if effective_start > month_end:
                    continue
                create_subscription_invoice_item(
                    user=user,
                    plan=plan,
                    billing_subject_type=subject_type,
                    billing_subject=subject,
                    start_date=effective_start,
                    expiry_date=month_end,
                    full_month=True,
                    description=f"{self._get_subject_name(subject_type, subject)} - {plan.name} subscription ({effective_start:%d %b} – {month_end:%d %b})"
                )
            cursor = start_of_month(month_end + timedelta(days=1))


# ============================================================
# SCHOOL SUBSCRIPTION TASK
# ============================================================

class CreatesSchoolMonthlySubscriptionInvoiceItems(BaseSubscriptionBillingTask):
    """Backwards-looking school subscription invoice item creation."""
    SCHOOL_PLANS = {"businessgo", "businessplus", "premium", "prime"}

    def __init__(self):
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        billing_ceiling = last_completed_month_end(today)

        for user in User.objects.all():
            self._process_user(user, billing_ceiling)

    def _process_user(self, user, billing_ceiling):
        trial_end = user.free_trial_end_date
        billing_start = (
            trial_end + timedelta(days=1)
            if trial_end and trial_end < timezone.now().date()
            else user.date_joined.date()
        )

        plans = Plan.objects.filter(user=user).order_by("date_time_added")
        # Skip non-school plans
        plans = [p for p in plans if p.name.lower() in self.SCHOOL_PLANS]
        if not plans:
            return

        schools = School.objects.filter(user=user, is_deleted=False)

        for idx, plan in enumerate(plans):
            next_plan = plans[idx + 1] if idx + 1 < len(plans) else None
            plan_start, plan_end = self._get_billing_period(plan, next_plan, billing_start, billing_ceiling)
            if not plan_start:
                continue

            for school in schools:
                # Subjects: each campus or the school itself if no campus
                campuses = Campus.objects.filter(school=school)
                subjects = [(("campus", c)) for c in campuses if c.created_at.date() <= plan_end]
                if not subjects:
                    subjects = [("school", school)] if school.created_at.date() <= plan_end else []
                self._bill_period(user, plan, plan_start, plan_end, subjects, full_month_first=False)


# ============================================================
# STUDENT/FAMILY SUBSCRIPTION TASK
# ============================================================
class CreateStudentAndFamilySubscriptionInvoiceItems(BaseSubscriptionBillingTask):
    """StudentLite and Family billing."""
    STUDENT_PLANS = {"studentlite", "family"}

    def __init__(self):
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        billing_ceiling = last_completed_month_end(today)

        for user in User.objects.all():
            self._process_user(user, billing_ceiling)

    def _process_user(self, user, billing_ceiling):
        trial_end = user.free_trial_end_date
        billing_start = (
            trial_end + timedelta(days=1)
            if trial_end and trial_end < timezone.now().date()
            else user.date_joined.date()
        )

        plans = Plan.objects.filter(user=user).order_by("date_time_added")
        plans = [p for p in plans if p.name.lower() in self.STUDENT_PLANS]
        if not plans:
            return

        for idx, plan in enumerate(plans):
            next_plan = plans[idx + 1] if idx + 1 < len(plans) else None
            plan_start, plan_end = self._get_billing_period(plan, next_plan, billing_start, billing_ceiling)
            if not plan_start:
                continue

            plan_name = plan.name.lower()
            if plan_name == "studentlite":
                subjects = [(("user", user))]
                self._bill_period(user, plan, plan_start, plan_end, subjects, full_month_first=False)
            elif plan_name == "family":
                # Only approved children
                children_links = ParentChild.objects.filter(parent=user)
                subjects = [(("child", link.child)) for link in children_links if link.created_at.date() <= plan_end]
                self._bill_period(user, plan, plan_start, plan_end, subjects, full_month_first=False)

# ============================================================
# TASK 2: CREATE INVOICES ON 2ND OF MONTH (FROM UNPAID ITEMS)
# ============================================================
class CreateInvoicesFromUnpaidItems:
    """
    Runs on the 2nd of every month.
    Creates invoices only if unpaid subscription items exist.
    """

    def __init__(self):
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        if today.day != 2:
            return

        previous_month = (today.replace(day=1) - timedelta(days=1)).strftime("%B %Y")

        for user in User.objects.all():
            unpaid_items = InvoiceItem.objects.filter(
                user=user,
                item_type="subscription",
                is_paid=False,
                invoice__isnull=True,
            )

            if not unpaid_items.exists():
                continue

            with transaction.atomic():
                invoice = Invoice.objects.create(
                    user=user,
                    purpose=f"Invoice for {previous_month}",
                )

                unpaid_items.update(invoice=invoice)
                invoice.recalculate_amount()
                send_invoice_email(invoice)

# ============================================================
# TASK 3: MARK ITEMS PAID WHEN INVOICE IS PAID
# ============================================================

def finalize_invoice_payment(invoice: Invoice):
    """
    Marks invoice items paid and locks invoice.
    """
    with transaction.atomic():
        invoice.items.update(is_paid=True)
        invoice.is_used = True
        invoice.save(update_fields=["is_used"])




def update_user_subscription_status():
    """
    Deactivates expired invoices.
    """
    today = timezone.now().date()

    expired_invoices = Invoice.objects.filter(
        expiry_date__lt=today,
        is_active=True,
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



COMMISSION_RATE = Decimal("0.20")
MAX_COMMISSIONS_PER_REFERRAL = 12


def generate_commissions():
    """
    Generate commissions for paid invoices.
    Partners earn 20% of invoice amount for up to 12 invoices per referral.
    Safe to run multiple times (idempotent).
    """

    referrals = (
        Referral.objects
        .select_related("partner", "referred_user")
        .prefetch_related("commissions")
        .filter(active=True)
    )

    for referral in referrals:
        # How many commissions already exist for this referral
        existing_count = referral.commissions.count()

        if existing_count >= MAX_COMMISSIONS_PER_REFERRAL:
            # Referral has completed 1 year worth of commissions
            referral.active = False
            referral.save(update_fields=["active"])
            continue

        remaining_slots = MAX_COMMISSIONS_PER_REFERRAL - existing_count

        # Paid invoices that do NOT yet have a commission
        paid_invoices = (
            Invoice.objects
            .filter(
                user=referral.referred_user,
                paid=True,
            )
            .exclude(
                commissions__referral=referral
            )
            .order_by("created_at")[:remaining_slots]
        )

        for invoice in paid_invoices:
            commission_amount = (invoice.amount * COMMISSION_RATE).quantize(Decimal("0.01"))

            Commission.objects.create(
                referral=referral,
                invoice=invoice,
                amount=commission_amount,
                paid=False,
            )

            print(
                f"Commission created: ₦{commission_amount} "
                f"for partner {referral.partner.user.email} "
                f"(invoice #{invoice.id})"
            )

def generate_monthly_payouts():
    """
    Groups all unmigrated commissions into payouts.
    Does NOT mark payouts as paid.
    Safe to run multiple times.
    """

    partners = Partner.objects.filter(active=True)

    for partner in partners:
        # Commissions not yet migrated into a payout
        commissions = (
            Commission.objects
            .select_related("referral")
            .filter(
                referral__partner=partner,
                migrated=False
            )
        )

        if not commissions.exists():
            continue

        total_amount = commissions.aggregate(
            total=Sum("amount")
        )["total"] or 0

        if total_amount <= 0:
            continue

        with transaction.atomic():
            payout = Payout.objects.create(
                partner=partner,
                total_amount=total_amount,
                paid=False,
                paid_at=None,
            )

            payout.commissions.set(commissions)

            # Mark commissions as migrated (locked into this payout)
            commissions.update(migrated=True)

        print(
            f"Payout created for {partner.user.email} | "
            f"Amount: ₦{total_amount} | "
            f"Commissions: {commissions.count()}"
        )


def paystack_headers():
    keys = get_paystack_keys()
    secret_key = keys["secret_key"]
    headers = {"Authorization": f"Bearer {secret_key}", "Content-Type": "application/json",}
    return headers

MAX_RETRIES = 3

def execute_pending_payouts():
    unpaid_payouts = Payout.objects.filter(paid=False)

    for payout in unpaid_payouts:
        partner = payout.partner

        if not partner.user.account_detail.recipient_code:
            continue

        attempt_count = payout.attempts.count()
        if attempt_count >= MAX_RETRIES:
            continue

        attempt = PayoutAttempt.objects.create(
            payout=payout,
            attempt_number=attempt_count + 1,
            status="pending",
        )

        payload = {
            "source": "balance",
            "amount": int(Decimal(payout.total_amount) * 100),
            "recipient": partner.user.account_detail.recipient_code,
            "reason": f"SchoolMummy Partner Payout {payout.reference}",
            "reference": payout.reference,
        }

        try:
            response = requests.post(
                "https://api.paystack.co/transfer",
                headers=paystack_headers(),
                json=payload,
                timeout=30,
            )

            data = response.json()
            attempt.response_payload = data

            if response.status_code == 200 and data.get("status") is True:
                payout.transfer_code = data["data"]["transfer_code"]
                payout.save(update_fields=["transfer_code"])

                attempt.status = "success"
            else:
                attempt.status = "failed"
                attempt.error_message = data.get("message")

        except Exception as e:
            attempt.status = "failed"
            attempt.error_message = str(e)

        attempt.save()