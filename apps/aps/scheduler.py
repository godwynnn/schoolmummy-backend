from apscheduler.schedulers.background import BackgroundScheduler
from django.utils import timezone
import logging

from apps.academy.services import (
    create_user_monthly_subscriptions, update_user_paid_status,
    PromotionService, RankingService, ReportService, RolloverService
)
from apps.academy.models import School, Session, AcademicCycle
from apps.student.models import Student

logger = logging.getLogger(__name__)


def run_academic_tasks():
    """Automated academic tasks: reports, ranking, promotion."""
    now = timezone.now()
    current_sessions = Session.objects.filter(is_current=True)

    for session in current_sessions:
        current_cycles = AcademicCycle.objects.filter(session=session, is_current=True)
        for cycle in current_cycles:
            # Generate/update reports for all students
            for student in Student.objects.filter(current_class__school=session.school):
                try:
                    ReportService.generate_student_report(student, session, cycle)
                except Exception as e:
                    logger.error(f"[ReportService] Error generating report for {student}: {e}")

            # Rank students per class
            classrooms = set(Student.objects.filter(
                current_class__school=session.school
            ).values_list("current_class", flat=True))

            for classroom_id in classrooms:
                try:
                    classroom = session.school.class_set.get(id=classroom_id)
                    RankingService.rank_students(classroom, session, cycle)
                except Exception as e:
                    logger.error(f"[RankingService] Error ranking students in {classroom_id}: {e}")

            # Run promotions at end of academic year (August default)
            if now.month == 8:  # adjust to your policy
                try:
                    PromotionService.promote_students(session, cycle)
                except Exception as e:
                    logger.error(f"[PromotionService] Error promoting students in {session}: {e}")


def run_rollover_tasks():
    """Start a new academic session yearly (July/August)."""
    now = timezone.now()
    if now.month in [7, 8]:  # start of session window
        for school in School.objects.all():
            try:
                RolloverService.start_new_session(school)
            except Exception as e:
                logger.error(f"[RolloverService] Error rolling over session for {school}: {e}")


def start_scheduler():
    """Initialize APScheduler with recurring jobs."""
    scheduler = BackgroundScheduler()

    # ---------------------------
    # Maintenance services
    # ---------------------------
    # scheduler.add_job(create_session, "cron", hour=0, minute=0)  # daily
    # scheduler.add_job(set_current_session, "cron", hour=1, minute=0)  # daily
    # scheduler.add_job(create_terms, "cron", hour=2, minute=0)  # daily
    # scheduler.add_job(update_terms, "cron", hour=3, minute=0)  # daily

    # ---------------------------
    # Subscriptions
    # ---------------------------
    scheduler.add_job(create_user_monthly_subscriptions, "cron", day=1, hour=4, minute=0)  # monthly
    scheduler.add_job(update_user_paid_status, "cron", hour=5, minute=0)  # daily

    # ---------------------------
    # Academic services
    # ---------------------------
    scheduler.add_job(run_academic_tasks, "cron", hour=6, minute=0)  # daily
    scheduler.add_job(run_rollover_tasks, "cron", day=1, month="7-8", hour=7, minute=0)  # yearly

    scheduler.start()
    logger.info("APScheduler started with academic + maintenance tasks.")
