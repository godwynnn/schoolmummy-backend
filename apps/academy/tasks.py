from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore
from academy.services import PromotionService, RolloverService
from academy.models import Session, Term, School

def run_promotions():
    session = Session.objects.filter(is_active=True).first()
    term = Term.objects.filter(is_active=True).first()
    if session and term:
        PromotionService.promote_students(session, term)

def run_rollover():
    for school in School.objects.all():
        RolloverService.start_new_session(school)

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_jobstore(DjangoJobStore(), "default")

    # Promotion job – end of term (example: June + December)
    scheduler.add_job(
        run_promotions,
        trigger="cron",
        month="6,12",
        day="last",
        hour=23,
        minute=59,
        id="promotion_job",
        replace_existing=True,
    )

    # Rollover job – start of new session (example: Sept 1st)
    scheduler.add_job(
        run_rollover,
        trigger="cron",
        month="9",
        day=1,
        hour=0,
        minute=5,
        id="rollover_job",
        replace_existing=True,
    )

    scheduler.start()
