import logging
from django.conf import settings
from apps.ai.tasks import generate_daily_exciting_things
from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore, register_events

from apps.aps.tasks import (
    CreateInvoicesFromUnpaidItems,
    CreatesSchoolMonthlySubscriptionInvoiceItems,
    CreateStudentAndFamilySubscriptionInvoiceItems,
    execute_pending_payouts,
    generate_commissions,
    generate_monthly_payouts,
    send_unpaid_invoice_reminders,
    send_welcome_emails,
    update_user_subscription_status,
)

logger = logging.getLogger(__name__)


def start_scheduler():
    """
    Starts APScheduler with DjangoJobStore.

    DEV:
        - Interval-based jobs (fast feedback)

    PROD:
        - Cron-based jobs (deterministic execution)
    """

    scheduler = BackgroundScheduler(
        timezone=settings.TIME_ZONE,
        jobstores={"default": DjangoJobStore()},
    )

    # Register APScheduler event listeners (job execution, errors, etc.)
    register_events(scheduler)

    if settings.DEBUG:
        # ==========================
        # DEVELOPMENT (FAST TESTING)
        # ==========================

        scheduler.add_job(
            CreateStudentAndFamilySubscriptionInvoiceItems,
            "interval",
            minutes=1,
            id="create_student_family_items_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        scheduler.add_job(
            generate_daily_exciting_things,
            "interval",
            minutes=1,
            id="generate_daily_exciting_things",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            CreatesSchoolMonthlySubscriptionInvoiceItems,
            "interval",
            minutes=1,
            id="create_school_subscription_items_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            CreateInvoicesFromUnpaidItems,
            "interval",
            minutes=1,
            id="create_invoices_from_items_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            update_user_subscription_status,
            "interval",
            minutes=1,
            id="update_subscription_status_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_unpaid_invoice_reminders,
            "interval",
            minutes=1,
            id="send_invoice_reminders_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            generate_commissions,
            "interval",
            minutes=1,
            id="generate_commissions_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            generate_monthly_payouts,
            "interval",
            minutes=1,
            id="generate_monthly_payouts_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            execute_pending_payouts,
            "interval",
            minutes=1,
            id="execute_pending_payouts_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_welcome_emails,
            "interval",
            minutes=4,
            id="send_welcome_emails_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        logger.info("APScheduler started in DEVELOPMENT mode (DjangoJobStore).")

    else:
        # ==========================
        # PRODUCTION (STABLE CRON)
        # ==========================
        # scheduler.add_job(
        #     generate_daily_exciting_things,
        #     trigger="cron",
        #     hour=2,              # 2 AM server time
        #     minute=0,
        #     id="generate_daily_exciting_things",
        #     replace_existing=True,
        #     max_instances=1,
        #     coalesce=True,
        # )

        scheduler.add_job(
            generate_daily_exciting_things,
            "interval",
            minutes=1,
            id="generate_daily_exciting_things",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        scheduler.add_job(
            CreateStudentAndFamilySubscriptionInvoiceItems,
            "cron",
            day=1,
            hour=0,
            minute=30,
            id="create_student_family_items_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            CreatesSchoolMonthlySubscriptionInvoiceItems,
            "cron",
            day=1,
            hour=1,
            minute=0,
            id="create_school_subscription_items_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            CreateInvoicesFromUnpaidItems,
            "cron",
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
            "cron",
            hour=5,
            minute=0,
            id="update_subscription_status_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            send_unpaid_invoice_reminders,
            "cron",
            hour=6,
            minute=0,
            id="send_invoice_reminders_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 DAILY commission generation
        scheduler.add_job(
            generate_commissions,
            "cron",
            hour=1,
            minute=0,
            id="generate_commissions_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Payout generation (24th)
        scheduler.add_job(
            generate_monthly_payouts,
            "cron",
            day=24,
            hour=2,
            minute=0,
            id="generate_monthly_payouts_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Payout execution (25th)
        scheduler.add_job(
            execute_pending_payouts,
            "cron",
            day=25,
            hour=2,
            minute=0,
            id="execute_pending_payouts_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Welcome emails (still interval-based)
        scheduler.add_job(
            send_welcome_emails,
            "interval",
            minutes=4,
            id="send_welcome_emails_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        logger.info("APScheduler started in PRODUCTION mode (DjangoJobStore).")

    scheduler.start()
