# apps/academy/tasks.py
import calendar
from decimal import Decimal
import threading
from datetime import date, timedelta

from django.utils import timezone
from django.template.loader import render_to_string

from apps.academy.models import Campus, School
from apps.authentication.models import User
from apps.parents.models import ParentChild
from apps.partners.models import Commission, Partner, Payout, Referral
from apps.utils.email_sender import resend_sendmail
from decouple import config
from paystackapi.paystack import Paystack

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
