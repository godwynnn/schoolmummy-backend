from apscheduler.schedulers.background import BackgroundScheduler
import logging

from apps.academy.tasks import generate_reports_task, promote_students_task, rank_students_task, run_school_rollovers
from apps.aps.tasks import update_user_subsciption_status, CreateMonthlySubscriptions

logger = logging.getLogger(__name__)


def start_scheduler():
    """Initialize APScheduler with recurring jobs."""
    scheduler = BackgroundScheduler()

    scheduler.add_job(CreateMonthlySubscriptions, "cron", day=1, hour=4, minute=0)  # monthly
    # Daily — update user paid status
    scheduler.add_job(update_user_subsciption_status, "cron", hour=5, minute=0, id='daily_update_paid_status')

    # Daily — generate reports
    scheduler.add_job(generate_reports_task, 'cron', hour=2, minute=0, id='daily_reports')

    # Daily — rank students
    scheduler.add_job(rank_students_task, 'cron', hour=3, minute=0, id='daily_ranking')

    # Daily — check if promotion/rollover is due
    scheduler.add_job(promote_students_task, 'cron', hour=1, minute=0, id='daily_promotion_check')
    scheduler.add_job(run_school_rollovers, 'cron', day=1, hour=3, minute=0, id='daily_rollover')
    scheduler.start()
    logger.info("APScheduler started with academic + maintenance tasks.")
