# apps/academy/tasks.py
import calendar
import threading
from datetime import date, timedelta
from django.utils import timezone
from django.template.loader import render_to_string
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist

from decouple import config
from paystackapi.paystack import Paystack

from apps.account.models import Plan
from apps.email.models import ScheduledEmail
from apps.email.email_sender import sendmail
from apps.pay.models import MonthlySubscription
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


# === BILLING TASKS ===

class CreateMonthlySubscriptions:
    """
    Automatically creates monthly subscription invoices for all users
    based on their plan history and billing cycles.
    """

    def __init__(self) -> None:
        TaskRunner(self.task).start()

    def task(self, **kwargs):
        today = timezone.now().date()

        for user in User.objects.all():
            plan_changes = Plan.objects.filter(user=user).order_by("date_time_added")
            if not plan_changes.exists():
                continue

            # Start from the first plan activation
            subscription_start = plan_changes.first().date_time_added.date()

            # Determine the last month we should invoice for
            if today.day > 1:
                target_month, target_year = today.month - 1, today.year
            else:
                target_month, target_year = today.month - 2, today.year
            if target_month <= 0:
                target_month += 12
                target_year -= 1

            current_year, current_month = subscription_start.year, subscription_start.month

            # Iterate month by month until target
            while (current_year < target_year) or (
                current_year == target_year and current_month <= target_month
            ):
                last_day = calendar.monthrange(current_year, current_month)[1]
                invoice_start = date(current_year, current_month, 1)
                invoice_end = date(current_year, current_month, last_day)

                total_amount = 0
                # Sum amounts across plan periods overlapping this month
                for i, plan in enumerate(plan_changes):
                    plan_start = max(plan.date_time_added.date(), invoice_start)
                    next_change = (
                        plan_changes[i + 1].date_time_added.date()
                        if i + 1 < len(plan_changes)
                        else None
                    )
                    plan_end = min(next_change - timedelta(days=1), invoice_end) if next_change else invoice_end

                    if plan_start > plan_end:
                        continue

                    days_in_month = last_day
                    days_used = (plan_end - plan_start).days + 1
                    daily_rate = plan.price / days_in_month
                    total_amount += daily_rate * days_used

                if total_amount <= 0:
                    # Skip months where user had no active paid plan
                    self._next_month(current_month, current_year)
                    continue

                # Avoid duplicate invoices
                if not MonthlySubscription.objects.filter(
                    user=user,
                    start_date=invoice_start,
                    expiry_date=invoice_end,
                ).exists():
                    last_active_plan = plan_changes.filter(date_time_added__lte=invoice_end).last()
                    MonthlySubscription.objects.create(
                        user=user,
                        purpose=f"{invoice_start.strftime('%B %Y')}, {last_active_plan.name} Subscription",
                        amount=round(total_amount, 2),
                        start_date=invoice_start,
                        expiry_date=invoice_end,
                    )

                current_month, current_year = self._next_month(current_month, current_year)

    @staticmethod
    def _next_month(month: int, year: int):
        """Helper to roll over months correctly."""
        if month == 12:
            return 1, year + 1
        return month + 1, year


def update_user_subsciption_status():
    """Deactivate expired subscriptions and mark them as expired."""
    today = timezone.now().date()
    expired_subs = MonthlySubscription.objects.filter(expiry_date__lt=today, is_active=True)
    for sub in expired_subs:
        sub.is_active = False
        sub.is_expired = True
        sub.save(update_fields=["is_active", "is_expired"])
        print(f"Subscription expired for {sub.user.username}.")