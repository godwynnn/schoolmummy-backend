import logging
from django.conf import settings
from apscheduler.schedulers.background import BackgroundScheduler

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
    Starts APScheduler with environment-aware configuration.

    DEV:
        - Interval-based (fast feedback)

    PROD:
        - Cron-based (deterministic, ordered execution)
    """
    scheduler = BackgroundScheduler(timezone=settings.TIME_ZONE)

    if settings.DEBUG:
        # ==========================
        # DEVELOPMENT (FAST TESTING)
        # ==========================

        # 🔹 StudentLite & Family → InvoiceItems
        scheduler.add_job(
            CreateStudentAndFamilySubscriptionInvoiceItems,
            trigger="interval",
            minutes=1,
            id="create_student_family_items_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 School monthly subscriptions → InvoiceItems
        scheduler.add_job(
            CreatesSchoolMonthlySubscriptionInvoiceItems,
            trigger="interval",
            minutes=1,
            id="create_school_subscription_items_dev",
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

        # 🔹 Update user subscription state
        scheduler.add_job(
            update_user_subscription_status,
            trigger="interval",
            minutes=1,
            id="update_subscription_status_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Send unpaid invoice reminders
        scheduler.add_job(
            send_unpaid_invoice_reminders,
            trigger="interval",
            minutes=1,
            id="send_invoice_reminders_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        # 🔹 Send unpaid invoice reminders
        scheduler.add_job(
            generate_commissions,
            trigger="interval",
            minutes=1,
            id="generate_commissions_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        # 🔹 Send unpaid invoice reminders
        scheduler.add_job(
            generate_monthly_payouts,
            trigger="interval",
            minutes=1,
            id="generate_monthly_payouts_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        # 🔹 Send unpaid invoice reminders
        scheduler.add_job(
            execute_pending_payouts,
            trigger="interval",
            minutes=1,
            id="execute_pending_payouts_dev",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        # 🔹 Welcome emails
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

        # 🔹 StudentLite & Family → InvoiceItems (1st of month, early)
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

        # 🔹 School monthly subscriptions → InvoiceItems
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

        # 🔹 Update subscription state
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

        # 🔹 Send unpaid invoice reminders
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
        
        # 🔹 Generate commissions (DAILY)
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

        # 🔹 Generate monthly payouts (24th)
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

        # 🔹 Execute payouts (25th)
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

        # 🔹 Welcome emails remain interval-based
        scheduler.add_job(
            send_welcome_emails,
            trigger="interval",
            minutes=4,
            id="send_welcome_emails_prod",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        logger.info("APScheduler started in PRODUCTION mode (cron triggers).")

    scheduler.start()
