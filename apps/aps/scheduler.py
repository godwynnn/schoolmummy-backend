import logging
from django.conf import settings
from apscheduler.schedulers.background import BackgroundScheduler

from apps.aps.tasks import (
    send_unpaid_invoice_reminders,
    send_welcome_emails,
    update_user_subscription_status,
    CreateInvoices,
)

logger = logging.getLogger(__name__)


def start_scheduler():
    """
    Starts APScheduler with environment-aware configuration.

    DEV:
        - interval-based (minutes / seconds)
    PROD:
        - cron-based (fixed time)
    """
    scheduler = BackgroundScheduler(timezone=settings.TIME_ZONE)

    if settings.DEBUG:
        # ==========================
        # DEVELOPMENT (FAST TESTING)
        # ==========================
        scheduler.add_job(
            CreateInvoices,
            trigger="interval",
            minutes=0.5,
            id="create_invoices_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            update_user_subscription_status,
            trigger="interval",
            minutes=0.5,
            id="update_subscription_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_unpaid_invoice_reminders,
            trigger="interval",
            minutes=0.5,
            id="send_invoice_reminders_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # ✅ WELCOME EMAILS (DEV)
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
        scheduler.add_job(
            CreateInvoices,
            trigger="cron",
            day=2,
            hour=4,
            minute=0,
            id="create_invoices_prod",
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

        # ✅ WELCOME EMAILS (PROD — INTERVAL, NOT CRON)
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
