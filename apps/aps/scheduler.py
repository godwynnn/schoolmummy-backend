import logging
from django.conf import settings
from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore, register_events

from apps.ai.tasks import generate_discoveries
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
    notify_teacher_on_contract,
    resend_or_approve_teacher_payment_invoice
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

    # Register APScheduler event listeners
    register_events(scheduler)

    if settings.DEBUG:
        logger.info("Starting APScheduler in DEVELOPMENT mode (interval-based jobs).")

        # Daily learning / AI content
        scheduler.add_job(
            generate_discoveries,
            "interval",
            minutes=1,
            id="generate_discoveries_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # Subscription & invoice jobs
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

        # Status updates and reminders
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

        # Commission & payout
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

        # Welcome emails (less frequent)
        scheduler.add_job(
            send_welcome_emails,
            "interval",
            minutes=4,
            id="send_welcome_emails_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )


        scheduler.add_job(
            notify_teacher_on_contract,
            "interval",
            minutes=1,
            id="send_notification_to_teacher_once_contract_payment_made",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            resend_or_approve_teacher_payment_invoice,
            trigger="interval",
            # seconds=1,
            days=1,
            id="resend_or_approve_teacher_payment_invoice",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

    else:
        logger.info("Starting APScheduler in PRODUCTION mode (cron-based jobs).")

        # 🔹 Daily learning / AI content at 2 AM
        scheduler.add_job(
            generate_discoveries,
            trigger="cron",
            hour=2,
            minute=0,
            id="generate_discoveries_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Student/family subscription items - 1st day monthly
        scheduler.add_job(
            CreateStudentAndFamilySubscriptionInvoiceItems,
            trigger="cron",
            day=1,
            hour=0,
            minute=30,
            id="create_student_family_items_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 School monthly subscription items - 1st day monthly
        scheduler.add_job(
            CreatesSchoolMonthlySubscriptionInvoiceItems,
            trigger="cron",
            day=1,
            hour=1,
            minute=0,
            id="create_school_subscription_items_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Create invoices from unpaid items - 2nd day monthly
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

        # 🔹 Update user subscription status daily at 5 AM
        scheduler.add_job(
            update_user_subscription_status,
            trigger="cron",
            hour=5,
            minute=0,
            id="update_subscription_status_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Unpaid invoice reminders daily at 6 AM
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

        # 🔹 Daily commission generation at 1 AM
        scheduler.add_job(
            generate_commissions,
            trigger="cron",
            hour=1,
            minute=0,
            id="generate_commissions_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Monthly payout generation - 24th at 2 AM
        scheduler.add_job(
            generate_monthly_payouts,
            trigger="cron",
            day=24,
            hour=2,
            minute=0,
            id="generate_monthly_payouts_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Payout execution - 25th at 2 AM
        scheduler.add_job(
            execute_pending_payouts,
            trigger="cron",
            day=25,
            hour=2,
            minute=0,
            id="execute_pending_payouts_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Welcome emails every 4 minutes (interval still OK for frequent small tasks)
        scheduler.add_job(
            send_welcome_emails,
            trigger="interval",
            minutes=4,
            id="send_welcome_emails_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        scheduler.add_job(
            notify_teacher_on_contract,
            trigger="interval",
            # seconds=1,
            minutes=1,
            id="send_notification_to_teacher_once_contract_payment_made",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        scheduler.add_job(
            resend_or_approve_teacher_payment_invoice,
            trigger="interval",
            # seconds=1,
            days=1,
            id="resend_or_approve_teacher_payment_invoice",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

    # Start the scheduler
    scheduler.start()
    logger.info("APScheduler started successfully.")


def contract_complete_status():
    pass
