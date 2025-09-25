# apps/academy/tasks.py
import datetime
import calendar
import threading
from datetime import date, timedelta
from django.utils import timezone
from django.template.loader import render_to_string
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q

from decouple import config
from paystackapi.paystack import Paystack
from paystackapi.transaction import Transaction

from apps.account.models import Plan
from apps.administrator.models import Administrator
from apps.email.models import ApprovalCode, Email, ScheduledEmail, get_all_receivers
from apps.academy.models import Class, Session, Term
from apps.email.email_sender import sendmail
from apps.pay.models import MonthlySubscription, Payments
from .threads import TaskRunner


# === PAYSTACK CONFIG ===
ENV = config("ENV")

if ENV == "dev":
    PAYSTACK_PUBLIC_KEY = config("PAYSTACK_TEST_PUBLIC_KEY")
    PAYSTACK_SECRET_KEY = config("PAYSTACK_TEST_SECRET_KEY")
elif ENV == "prod":
    PAYSTACK_PUBLIC_KEY = config("PAYSTACK_PUBLIC_KEY")
    PAYSTACK_SECRET_KEY = config("PAYSTACK_SECRET_KEY")

paystack = Paystack(secret_key=PAYSTACK_SECRET_KEY)

BLUEMAX_ACADEMY_TEXT = "Bluemax Academy"


# === CORE ACADEMY TASKS ===

class CreateSession:
    """Automatically create a session depending on month."""

    def __init__(self, **kwargs) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        now = datetime.datetime.now()
        if now.month >= 7:  # New session starts July
            Session.objects.get_or_create(
                start_year=now.year, end_year=now.year + 1
            )
        else:
            Session.objects.get_or_create(
                start_year=now.year - 1, end_year=now.year
            )


class CreateTerm:
    """Ensure each session always has 3 terms."""

    def __init__(self, **kwargs) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        session = Session.objects.filter(is_past=False)
        for session in session:
            Term.objects.get_or_create(session=session, index=1)
            Term.objects.get_or_create(session=session, index=2)
            Term.objects.get_or_create(session=session, index=3)


class UpdateTerms:
    """Update current/past status of terms automatically."""

    def __init__(self, **kwargs) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        terms = Term.objects.filter(is_past=False)
        now = datetime.datetime.now()

        for term in terms:
            if term.index == 1:
                # First term (Aug - Dec)
                if now.month >= 8 and term.session.start_year == now.year:
                    term.is_current = True
                    terms.exclude(id=term.pk).update(is_current=False)
                elif term.session.start_year < now.year:
                    term.is_past, term.is_current = True, False
                term.save()

            elif term.index == 2:
                # Second term (Jan - Mar)
                if now.month < 4 and term.session.end_year == now.year:
                    term.is_current = True
                    terms.exclude(id=term.pk).update(is_current=False)
                elif now.month > 3 and term.session.start_year < now.year:
                    term.is_past, term.is_current = True, False
                term.save()

            elif term.index == 3:
                # Third term (Apr - Jul)
                if 4 <= now.month < 8 and term.session.end_year == now.year:
                    term.is_current = True
                    terms.exclude(id=term.pk).update(is_current=False)
                elif now.month > 7 and term.session.end_year == now.year:
                    term.is_past, term.is_current = True, False
                term.save()


class SetCurrentSession:
    """Mark latest active session as current."""

    def __init__(self, **kwargs) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        session = Session.objects.filter(is_past=False)
        for session in session:
            session.save()


# === EMAIL TASKS ===

class SendScheduledEmail:
    """Send queued scheduled emails in background."""

    def __init__(self) -> None:
        self.scheduled_emails = ScheduledEmail.objects.filter(is_completed=False)
        for scheduled_email in self.scheduled_emails:
            try:
                paid_subscription = Emailsubscription.objects.get(
                    scheduled_email=scheduled_email, payment__is_paid=True
                )
                TaskRunner(self.task, scheduled_email=scheduled_email).start()
            except ObjectDoesNotExist:
                continue

    def task(self, scheduled_email: ScheduledEmail = None, **kwargs):
        email = scheduled_email.email
        receiver_emails = scheduled_email.other_email_addresses.split(",")
        pending_ids = scheduled_email.pending_ids.split(",")

        if not email.is_personalized:
            message = render_to_string("emails/template.html", {})
            for id in pending_ids:
                user = User.objects.get(pk=id)
                receiver_emails.append(user.email)
            threading.Thread(
                target=sendmail, args=(receiver_emails[:500], message, message, email.subject)
            ).start()
        else:
            # Personalized sending logic
            if pending_ids:
                file_name = email.subject.lower().strip().replace(" ", "_")
                template_path = f"ads_email/templates/emails/{file_name}.html"
                with open(template_path, "w") as email_template:
                    email_template.write("{% autoescape off %}")
                    email_template.write(email.message)
                    email_template.write("{% endautoescape %}")

                limit = 500 if ENV == "production" else 50
                batch_sent = 0
                for user_id in pending_ids:
                    if batch_sent <= limit:
                        if user_id not in scheduled_email.successful_ids_array.split(","):
                            user = User.objects.get(pk=user_id)
                            email_context = {"user": user}
                            message = render_to_string(f"emails/{file_name}.html", email_context)
                            threading.Thread(
                                target=sendmail,
                                args=(receiver_emails, message, message, email.subject),
                            ).start()
                            batch_sent += 1


# === ADMIN BILLING TASKS ===

class CreateAdminMonthlySubscriptions:
    """Generate invoices for admins based on plan changes."""

    def __init__(self) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        admins = Administrator.objects.all()

        for admin in admins:
            plan_changes = Plan.objects.filter(user=admin.user).order_by("date_time_added")
            if not plan_changes.exists():
                continue

            subscription_start = plan_changes.first().date_time_added.date()
            last_invoice_month = today.month - 1 if today.day > 1 else today.month - 2
            last_invoice_year = today.year
            if last_invoice_month <= 0:
                last_invoice_month += 12
                last_invoice_year -= 1

            current_year = subscription_start.year
            current_month = subscription_start.month

            while (current_year < last_invoice_year) or (
                current_year == last_invoice_year and current_month <= last_invoice_month
            ):
                _, last_day = calendar.monthrange(current_year, current_month)
                invoice_start = date(current_year, current_month, 1)
                invoice_end = date(current_year, current_month, last_day)
                total_amount = 0

                for i, plan in enumerate(plan_changes):
                    plan_start = max(plan.date_time_added.date(), invoice_start)
                    if i + 1 < len(plan_changes):
                        next_plan_date = plan_changes[i + 1].date_time_added.date()
                        plan_end = min(next_plan_date - timedelta(days=1), invoice_end)
                    else:
                        plan_end = invoice_end

                    if plan_start > plan_end:
                        continue

                    days_in_month = last_day
                    days_used = (plan_end - plan_start).days + 1
                    daily_rate = plan.price / days_in_month
                    total_amount += daily_rate * days_used

                exists = MonthlySubscription.objects.filter(
                    user=admin.user, start_date=invoice_start, expiry_date=invoice_end
                ).exists()

                if total_amount > 0 and not exists:
                    plan_for_invoice = plan_changes.filter(
                        date_time_added__lte=invoice_end
                    ).last()
                    payment = Payments.objects.create(
                        user=admin.user,
                        amount=round(total_amount, 2),
                        purpose=f"{invoice_start.strftime('%B %Y')}, {plan_for_invoice.name} Subscription",
                    )
                    MonthlySubscription.objects.create(
                        user=admin.user,
                        payment=payment,
                        start_date=invoice_start,
                        expiry_date=invoice_end,
                    )

                if current_month == 12:
                    current_month = 1
                    current_year += 1
                else:
                    current_month += 1


class UpdateAdminPaidStatus:
    """Update expired flag for unpaid admin subscriptions."""

    def __init__(self) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()
        admins = Administrator.objects.all()

        for admin in admins:
            latest_plan = Plan.objects.filter(user=admin.user).order_by("date_time_added").last()
            if not latest_plan or latest_plan.name.lower() == "free":
                continue

            unpaid_subscriptions = MonthlySubscription.objects.filter(
                user=admin.user, payment__is_paid=False, expiry_date__lt=today
            ).exists()

            latest_plan.is_expired = unpaid_subscriptions
            latest_plan.save()
