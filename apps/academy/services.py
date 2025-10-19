from django.utils import timezone
from django.db.models import Q
from apps.academy.models import (
    PromotionRule, Session,AcademicCycle, School,)
from apps.authentication.models import User
from apps.pay.models import MonthlySubscription
from apps.student.models import PromotionHistory, Report, Score, Student
from django.db import transaction
# ----------------------------
# ACADEMIC CORE SERVICES
# ----------------------------

class PromotionService:
    @staticmethod
    def promote_students(session, academic_cycle, promoted_by=None):
        """
        Promote eligible students for the provided `session` and `academic_cycle`.

        Rules:
         - Prefer a PromotionRule targeted at (school, current_class). If none, fall back to any rule for the school.
         - If rule.criteria == 'auto' -> promote.
         - If rule.criteria == 'grade' -> promote only if student's report average >= rule.min_average (or school.promotion_pass_mark).
         - If rule.criteria == 'manual' -> skip (no automatic promotion).
         - If student has no next_class -> mark graduated.
         - Avoid duplicate PromotionHistory entries for the same student/session/academic_cycle.
        """
        promotions = []
        # Restrict to active students who are not graduated and who have a current class
        students_qs = Student.objects.filter(graduated=False, current_class__isnull=False)

        for student in students_qs:
            # Skip students not part of the same school/session if you need to (optional).
            # We assume students are promoted within their school using the provided session/academic_cycle.

            # 1) find the most specific promotion rule:
            rule = (
                PromotionRule.objects.filter(school=student.school, current_class=student.current_class).first()
                or PromotionRule.objects.filter(school=student.school).first()
            )

            if not rule:
                # No rule defined for this school/class -> skip
                continue

            # 2) avoid double-promoting: check if already promoted for this session & academic_cycle
            already_promoted = PromotionHistory.objects.filter(
                student=student, session=session, academic_cycle=academic_cycle
            ).exists()
            if already_promoted:
                continue

            # 3) obtain student's average for this session & academic_cycle (prefer Report.average_score)
            report = Report.objects.filter(student=student, session=session, academic_cycle=academic_cycle).first()
            student_avg = None
            if report and getattr(report, "average_score", None) is not None:
                student_avg = float(report.average_score)
            else:
                # fallback: try computing from Score objects for the student's report if exists
                if report:
                    scores = Score.objects.filter(report=report)
                    if scores.exists():
                        total = sum(s.value for s in scores)
                        student_avg = total / scores.count()

            # 4) decide promotion based on rule.criteria
            should_promote = False
            if rule.criteria == PromotionRule.AUTO:
                should_promote = True
            elif rule.criteria == PromotionRule.MANUAL:
                should_promote = False
            elif rule.criteria == PromotionRule.GRADE_BASED:
                threshold = None
                if rule.min_average not in (None, ""):
                    try:
                        threshold = float(rule.min_average)
                    except Exception:
                        threshold = None
                if threshold is None:
                    # fallback to school's promotion_pass_mark
                    try:
                        threshold = float(student.school.promotion_pass_mark)
                    except Exception:
                        threshold = None

                # If we don't have an average or a threshold, conservative approach -> skip promotion
                if student_avg is not None and threshold is not None:
                    should_promote = student_avg >= threshold
                else:
                    should_promote = False
            else:
                # unknown criteria - skip
                should_promote = False

            # 5) apply promotion (or graduation) inside transaction
            if should_promote:
                with transaction.atomic():
                    if student.current_class and student.current_class.next_class:
                        old_class = student.current_class
                        new_class = student.current_class.next_class
                        student.current_class = new_class
                        student.save(update_fields=["current_class"])

                        ph = PromotionHistory.objects.create(
                            student=student,
                            old_class=old_class,
                            new_class=new_class,
                            session=session,
                            academic_cycle=academic_cycle,
                            promoted_by=promoted_by,
                            date_time_added=timezone.now()
                        )
                        promotions.append(ph)
                    else:
                        # no next class -> graduate
                        student.graduated = True
                        student.save(update_fields=["graduated"])
                        ph = PromotionHistory.objects.create(
                            student=student,
                            old_class=student.current_class,
                            new_class=None,
                            session=session,
                            academic_cycle=academic_cycle,
                            promoted_by=promoted_by,
                            promoted_note="Graduated - no next class",
                            date_time_added=timezone.now()
                        )
                        promotions.append(ph)
            # else: skipped (manual or failing grade)

        return promotions


class ReportService:
    @staticmethod
    def generate_student_report(student, session, academic_cycle):
        report, _ = Report.objects.get_or_create(
            student=student,
            session=session,
            academic_cycle=academic_cycle
        )
        scores = Score.objects.filter(report=report)
        total = sum([s.total for s in scores])
        avg = total / scores.count() if scores.exists() else 0
        report.total_score = total
        report.average_score= avg
        report.save()
        return report


class RolloverService:
    @staticmethod
    def start_new_session(school):
        last_session = Session.objects.filter(school=school, is_current=True).first()
        if last_session:
            last_session.is_current = False
            last_session.save()

        new_session = Session.objects.create(
            school=school,
            name=f"{timezone.now().year}/{timezone.now().year+1}",
            start_date=timezone.now(),
            is_current=True,
        )
        return new_session


class RankingService:
    @staticmethod
    def rank_students(classroom, session, academic_cycle):
        reports = Report.objects.filter(
            student__current_class=classroom,
            session=session,
            academic_cycle=academic_cycle
        ).order_by("-average_score")
        rank = 1
        for report in reports:
            report.rank = rank
            report.save()
            rank += 1
        return reports


# ----------------------------
# SESSION & TERM SERVICES (for scheduler)
# ----------------------------

def create_session():
    """Ensure a session exists for the current year across all schools."""
    year = timezone.now().year
    for school in School.objects.all():
        if not Session.objects.filter(name=str(year), school=school).exists():
            Session.objects.create(
                school=school,
                name=str(year),
                start_date=timezone.now(),
                is_current=True
            )
            print(f"[Service] New session {year} created for {school.name}.")


def set_current_session():
    """Mark the current session as active for all schools."""
    current_year = str(timezone.now().year)
    for school in School.objects.all():
        try:
            Session.objects.filter(school=school).update(is_current=False)
            session = Session.objects.get(name=current_year, school=school)
            session.is_current = True
            session.save()
            print(f"[Service] {current_year} set as current session for {school.name}.")
        except Session.DoesNotExist:
            print(f"[Service] No session found for {school.name} in {current_year}.")


def create_academic_cycles():
    """Ensure 3 academic_cycles exist for each school in the current session."""
    for school in School.objects.all():
        current_session = Session.objects.filter(school=school, is_current=True).first()
        if not current_session:
            continue
        academic_cycles = ['First', 'Second', 'Third','Fourth','Fifth','Sixth','Seventh', 'Eight', 'Ninth','Tenth','Eleventh', 'Twelveth']
        for name in academic_cycles:
            if not AcademicCycle.objects.filter(session=current_session, school=school, name=name).exists():
                AcademicCycle.objects.create(
                    name=name,
                    session=current_session,
                    school=school,
                    start_date=timezone.now()
                )
                print(f"[Service] {name} created for {school.name}.")


def update_academic_cycles():
    """Close academic_cycles whose end date has passed."""
    now = timezone.now().date()
    expired_academic_cycles = AcademicCycle.objects.filter(Q(expiry_date__lt=now) & Q(is_current=True))
    for academic_cycle in expired_academic_cycles:
        academic_cycle.is_current = False
        academic_cycle.save()
        print(f"[Service] AcademicCycle {academic_cycle.name} closed for {academic_cycle.session.school.name}.")


# ----------------------------
# SUBSCRIPTION SERVICES (for scheduler)
# ----------------------------

def create_user_monthly_subscriptions():
    """Create monthly subscriptions for all admins."""
    users = User.objects.all()
    today = timezone.now().date()
    for user in users:
        if not MonthlySubscription.objects.filter(user=user, start_date__month=today.month).exists():
            MonthlySubscription.objects.create(
                user=user,
                start_date=today,
                expiry_date=today.replace(day=28)
            )
            print(f"Subscription created for {user.username}.")


def update_user_paid_status():
    """Deactivate expired subscriptions."""
    today = timezone.now().date()
    expired_subs = MonthlySubscription.objects.filter(expiry_date__lt=today, is_active=True)
    for sub in expired_subs:
        sub.is_active = False
        sub.save()
        print(f"Subscription expired for {sub.user.username}.")
