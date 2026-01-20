import logging
from django.conf import settings
from apscheduler.schedulers.background import BackgroundScheduler

from apps.aps.tasks import (
    CreateMonthlySubscriptionInvoiceItems,
    CreateInvoicesFromUnpaidItems,
    send_unpaid_invoice_reminders,
    send_welcome_emails,
    update_user_subscription_status,
)

logger = logging.getLogger(__name__)


def start_scheduler():
    """
    Starts APScheduler with environment-aware configuration.

    DEV:
        - interval-based (fast feedback)
    PROD:
        - cron-based (deterministic)
    """
    scheduler = BackgroundScheduler(timezone=settings.TIME_ZONE)

    if settings.DEBUG:
        # ==========================
        # DEVELOPMENT (FAST TESTING)
        # ==========================

        # 🔹 Monthly subscription usage → InvoiceItems
        scheduler.add_job(
            CreateMonthlySubscriptionInvoiceItems,
            trigger="interval",
            minutes=1,
            id="create_monthly_subscription_items_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Aggregate unpaid InvoiceItems → Invoices
        scheduler.add_job(
            CreateInvoicesFromUnpaidItems,
            trigger="interval",
            minutes=1,
            id="create_invoices_from_items_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            update_user_subscription_status,
            trigger="interval",
            minutes=1,
            id="update_subscription_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_unpaid_invoice_reminders,
            trigger="interval",
            minutes=1,
            id="send_invoice_reminders_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_welcome_emails,
            trigger="interval",
            minutes=4,
            id="send_welcome_emails_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        logger.info("APScheduler started in DEVELOPMENT mode (interval triggers).")

    else:
        # ==========================
        # PRODUCTION (STABLE CRON)
        # ==========================

        # 🔹 Generate monthly subscription InvoiceItems
        scheduler.add_job(
            CreateMonthlySubscriptionInvoiceItems,
            trigger="cron",
            hour=1,
            minute=0,
            id="create_monthly_subscription_items_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Aggregate unpaid items → invoices (2nd of month)
        scheduler.add_job(
            CreateInvoicesFromUnpaidItems,
            trigger="cron",
            day=2,
            hour=4,
            minute=0,
            id="create_invoices_from_items_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            update_user_subscription_status,
            trigger="cron",
            hour=5,
            minute=0,
            id="update_subscription_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_unpaid_invoice_reminders,
            trigger="cron",
            hour=6,
            minute=0,
            id="send_invoice_reminders_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # Welcome emails intentionally interval-based
        scheduler.add_job(
            send_welcome_emails,
            trigger="interval",
            minutes=4,
            id="send_welcome_emails_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        logger.info("APScheduler started in PRODUCTION mode.")

    scheduler.start()
