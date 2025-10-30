from django.utils import timezone

from apps.academy.services import (
    PromotionService,
    ReportService,
    RankingService,
    RolloverService,
)
from apps.academy.models import AcademicCycle, Session, School
from apps.student.models import Student

# ───────────────────────────────
# 🎓 STUDENT PROMOTION TASK
# ───────────────────────────────
def promote_students_task():
    """Automatically promote eligible students for all active schools."""
    today = timezone.now().date()
    promoted_count = 0

    for school in School.objects.filter(is_deleted=False):
        current_session = Session.objects.filter(school=school, is_current=True).first()
        if not current_session:
            continue

        academic_cycle = school.academic_cycle_type
        promotions = PromotionService.promote_students(
            session=current_session,
            academic_cycle=academic_cycle,
            promoted_by=None,
        )
        promoted_count += len(promotions)

    print(f"[{today}] Promotion task completed. {promoted_count} students promoted.")
    return promoted_count


# ───────────────────────────────
# 📊 REPORT GENERATION TASK
# ───────────────────────────────
def generate_reports_task():
    """Generate or update reports for all students in the current session."""
    today = timezone.now().date()
    generated_count = 0

    for school in School.objects.filter(is_deleted=False):
        current_session = Session.objects.filter(school=school, is_current=True).first()
        if not current_session:
            continue

        for student in Student.objects.filter(school=school, graduated=False):
            ReportService.generate_student_report(
                student=student,
                session=current_session,
                academic_cycle=school.academic_cycle_type,
            )
            generated_count += 1

    print(f"[{today}] Report generation completed. {generated_count} reports updated.")
    return generated_count


# ───────────────────────────────
# 🧮 STUDENT RANKING TASK
# ───────────────────────────────
def rank_students_task():
    """Rank students in each class for the active session."""
    today = timezone.now().date()
    ranked_classes = 0

    for school in School.objects.filter(is_deleted=False):
        current_session = Session.objects.filter(school=school, is_current=True).first()
        if not current_session:
            continue

        for classroom in school.classes.all():
            RankingService.rank_students(
                classroom=classroom,
                session=current_session,
                academic_cycle=school.academic_cycle_type,
            )
            ranked_classes += 1

    print(f"[{today}] Ranking completed. {ranked_classes} classes ranked.")
    return ranked_classes


# ───────────────────────────────
# 🏫 ROLLOVER TASK
# ───────────────────────────────
def run_school_rollovers():
    """
    Central scheduler task that:
    1. Advances academic cycle (term/semester) when due.
    2. Promotes students & starts a new session if school reached session_end_month.
    """

    now = timezone.now()
    promoted_summary = []
    cycle_summary = []
    session_summary = []

    for school in School.objects.all():
        session = Session.objects.filter(school=school, is_current=True).first()
        academic_cycle = (
            AcademicCycle.objects.filter(school=school, session=session, is_current=True).first()
            if session else None
        )

        if not session or not academic_cycle:
            continue

        # 🧭 1️⃣ Advance academic cycle mid-year (e.g., from 1st → 2nd term)
        next_cycle = RolloverService.advance_academic_cycle(school)
        if next_cycle:
            cycle_summary.append(f"{school.name}: advanced to {next_cycle.name}")
            continue  # Still in same session; no promotion yet

        # 🏫 2️⃣ At end of final cycle → promote & start new session
        if school.session_end_month == now.month:
            promotions = PromotionService.promote_students(
                session=session, academic_cycle=academic_cycle, promoted_by=None
            )
            promoted_summary.append(f"{school.name}: {len(promotions)} promoted")

            new_session = RolloverService.start_new_session(school)
            if new_session:
                session_summary.append(f"{school.name}: started {new_session.name}")

    print("📘 Cycle Advancement:", cycle_summary)
    print("🎓 Promotions:", promoted_summary)
    print("🏫 New Sessions:", session_summary)