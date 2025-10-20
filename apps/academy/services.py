from django.utils import timezone
from django.db import transaction
from apps.academy.models import AcademicCycle, PromotionRule, School, Session
from apps.student.models import PromotionHistory, Report, Score, Student


# ───────────────────────────────
# 🎓 PROMOTION SERVICE
# ───────────────────────────────
class PromotionService:
    @staticmethod
    def promote_students(session, academic_cycle, promoted_by=None):
        """
        Promote eligible students for the provided session and academic cycle.

        Rules:
         - If PromotionRule.criteria == 'auto' → promote.
         - If PromotionRule.criteria == 'grade' → promote if report average ≥ rule.min_average.
         - If PromotionRule.criteria == 'manual' → skip (manual promotion only).
         - If no next_class → mark as graduated.
         - Avoid duplicate PromotionHistory entries.
        """
        promotions = []
        students = Student.objects.filter(graduated=False, current_class__isnull=False)

        for student in students:
            # 1️⃣ Get applicable promotion rule
            rule = (
                PromotionRule.objects.filter(
                    school=student.school,
                    current_class=student.current_class
                ).first()
                or PromotionRule.objects.filter(school=student.school).first()
            )
            if not rule:
                continue

            # 2️⃣ Skip already promoted students
            if PromotionHistory.objects.filter(
                student=student,
                session=session,
                academic_cycle=academic_cycle
            ).exists():
                continue

            # 3️⃣ Compute student average (prefer report average)
            report = Report.objects.filter(
                student=student,
                session=session,
                academic_cycle=academic_cycle
            ).first()

            if not report:
                continue

            student_avg = (
                float(report.average_score)
                if getattr(report, "average_score", None) is not None
                else None
            )

            # fallback if report.average_score missing
            if student_avg is None:
                scores = Score.objects.filter(report=report)
                if scores.exists():
                    total = sum(s.value for s in scores)
                    student_avg = total / scores.count()

            # 4️⃣ Determine eligibility
            should_promote = False
            if rule.criteria == PromotionRule.AUTO:
                should_promote = True
            elif rule.criteria == PromotionRule.GRADE_BASED:
                try:
                    threshold = float(rule.min_average or student.school.promotion_pass_mark)
                except Exception:
                    threshold = None
                should_promote = student_avg is not None and threshold is not None and student_avg >= threshold
            # Manual or unknown criteria → skip

            # 5️⃣ Apply promotion or graduation
            if should_promote:
                with transaction.atomic():
                    old_class = student.current_class
                    next_class = getattr(old_class, "next_class", None)

                    if next_class:
                        student.current_class = next_class
                        student.save(update_fields=["current_class"])
                        note = None
                    else:
                        student.graduated = True
                        student.save(update_fields=["graduated"])
                        note = "Graduated - no next class"

                    ph = PromotionHistory.objects.create(
                        student=student,
                        old_class=old_class,
                        new_class=next_class,
                        session=session,
                        academic_cycle=academic_cycle,
                        promoted_by=promoted_by,
                        promoted_note=note,
                        date_time_added=timezone.now(),
                    )
                    promotions.append(ph)

        return promotions


# ───────────────────────────────
# 📊 REPORT SERVICE
# ───────────────────────────────
class ReportService:
    @staticmethod
    def generate_student_report(student, session, academic_cycle):
        """Generate or update a student's report based on scores."""
        report, _ = Report.objects.get_or_create(
            student=student,
            session=session,
            academic_cycle=academic_cycle
        )

        scores = Score.objects.filter(report=report)
        if scores.exists():
            total = sum(s.total for s in scores)
            avg = total / scores.count()
        else:
            total, avg = 0, 0

        report.total_score = total
        report.average_score = avg
        report.save(update_fields=["total_score", "average_score"])
        return report


# ───────────────────────────────
# 🧮 RANKING SERVICE
# ───────────────────────────────
class RankingService:
    @staticmethod
    def rank_students(classroom, session, academic_cycle):
        """Rank students by average score descending."""
        reports = Report.objects.filter(
            student__current_class=classroom,
            session=session,
            academic_cycle=academic_cycle
        ).order_by("-average_score")

        for i, report in enumerate(reports, start=1):
            report.rank = i
            report.save(update_fields=["rank"])

        return reports


# ───────────────────────────────
# 🏫 ROLLOVER SERVICE (Improved)
# ───────────────────────────────
class RolloverService:
    @staticmethod
    @transaction.atomic
    def start_new_session(school:School):
        """
        Start a new academic session for a school respecting
        session_start_month and session_end_month.
        Auto-creates academic cycles and marks the first as current.
        """
        now = timezone.now()
        current_month = now.month

        # Only start a new session if it's the school-defined start month
        if school.session_start_month != current_month:
            return None  # Not time for rollover yet

        # End current session if exists
        current = Session.objects.filter(school=school, is_current=True).first()
        if current:
            current.is_current = False
            current.save(update_fields=["is_current"])

        # Compute session name: e.g., "2025/2026"
        start_year = now.year
        end_year = start_year + 1 if school.session_start_month <= school.session_end_month else start_year
        session_name = f"{start_year}/{end_year}"

        # Compute exact start date based on session_start_month
        start_date = now.replace(month=school.session_start_month, day=1)

        # Create new session
        new_session = Session.objects.create(
            school=school,
            name=session_name,
            start_date=start_date,
            is_current=True,
        )

        # Create academic cycles (terms/semesters)
        num_cycles = school.academic_cycles or 3
        cycle_type = school.academic_cycle_type or "term"
        for i in range(1, num_cycles + 1):
            suffix = "st" if i == 1 else "nd" if i == 2 else "rd" if i == 3 else "th"
            name = f"{i}{suffix} {cycle_type.capitalize()}"
            AcademicCycle.objects.create(
                school=school,
                session=new_session,
                name=name,
                index=i,
                is_current=(i == 1),
                start_date=start_date if i == 1 else None,
            )

        return new_session

    @staticmethod
    @transaction.atomic
    def advance_academic_cycle(school):
        """
        Advance the current academic cycle for a school.
        If the last cycle has ended, signal that session rollover is due.
        """
        session = Session.objects.filter(school=school, is_current=True).first()
        if not session:
            return None

        current_cycle = AcademicCycle.objects.filter(
            school=school, session=session, is_current=True
        ).first()
        if not current_cycle:
            return None

        next_cycle = AcademicCycle.objects.filter(
            school=school, session=session, index=current_cycle.index + 1
        ).first()

        # End current cycle
        current_cycle.is_current = False
        current_cycle.end_date = timezone.now()
        current_cycle.save(update_fields=["is_current", "end_date"])

        if next_cycle:
            # Advance to next cycle
            next_cycle.is_current = True
            next_cycle.start_date = timezone.now()
            next_cycle.save(update_fields=["is_current", "start_date"])
            return next_cycle

        # No next cycle → session rollover due
        return None
