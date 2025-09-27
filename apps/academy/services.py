from django.utils import timezone
from django.db.models import Q
from apps.academy.models import (
    PromotionRule, Session,Term, School,)
from apps.student.models import PromotionHistory, Report, Score, Student

# ----------------------------
# ACADEMIC CORE SERVICES
# ----------------------------

class PromotionService:
    @staticmethod
    def promote_students(session, term):
        promotions = []
        for student in Student.objects.filter(is_graduated=False):
            rule = PromotionRule.objects.filter(
                school=student.school
            ).first()

            if not rule:
                continue

            if rule.auto_promote_all or student.average_score >= rule.promotion_pass_mark:
                if student.current_class and student.current_class.next_class:
                    old_class = student.current_class
                    new_class = student.current_class.next_class
                    student.current_class = new_class
                    student.save()

                    promotions.append(
                        PromotionHistory.objects.create(
                            student=student,
                            old_class=old_class,
                            new_class=new_class,
                            session=session,
                            term=term,
                            promoted_by=None  # system promotion
                        )
                    )
                else:
                    student.is_graduated = True
                    student.save()
        return promotions


class ReportService:
    @staticmethod
    def generate_student_report(student, session, term):
        report, _ = Report.objects.get_or_create(
            student=student,
            session=session,
            term=term
        )
        scores = Score.objects.filter(report=report)
        total = sum([s.value for s in scores])
        avg = total / scores.count() if scores.exists() else 0
        report.total_score = total
        report.average_score = avg
        report.save()
        return report


class RolloverService:
    @staticmethod
    def start_new_session(school):
        last_session = Session.objects.filter(school=school, is_active=True).first()
        if last_session:
            last_session.is_active = False
            last_session.save()

        new_session = Session.objects.create(
            school=school,
            name=f"{timezone.now().year}/{timezone.now().year+1}",
            start_date=timezone.now(),
            is_active=True,
        )
        return new_session


class RankingService:
    @staticmethod
    def rank_students(classroom, session, term):
        reports = Report.objects.filter(
            student__current_class=classroom,
            session=session,
            term=term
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
                is_active=True
            )
            print(f"[Service] New session {year} created for {school.name}.")


def set_current_session():
    """Mark the current session as active for all schools."""
    current_year = str(timezone.now().year)
    for school in School.objects.all():
        try:
            Session.objects.filter(school=school).update(is_active=False)
            session = Session.objects.get(name=current_year, school=school)
            session.is_active = True
            session.save()
            print(f"[Service] {current_year} set as current session for {school.name}.")
        except Session.DoesNotExist:
            print(f"[Service] No session found for {school.name} in {current_year}.")


def create_terms():
    """Ensure 3 terms exist for each school in the current session."""
    for school in School.objects.all():
        current_session = Session.objects.filter(school=school, is_active=True).first()
        if not current_session:
            continue
        term_names = ["First Term", "Second Term", "Third Term"]
        for name in term_names:
            if not Term.objects.filter(session=current_session, school=school, name=name).exists():
                Term.objects.create(
                    name=name,
                    session=current_session,
                    school=school,
                    start_date=timezone.now()
                )
                print(f"[Service] {name} created for {school.name}.")


def update_terms():
    """Close terms whose end date has passed."""
    now = timezone.now().date()
    expired_terms = Term.objects.filter(Q(end_date__lt=now) & Q(is_active=True))
    for term in expired_terms:
        term.is_active = False
        term.save()
        print(f"[Service] Term {term.name} closed for {term.school.name}.")


# ----------------------------
# SUBSCRIPTION SERVICES (for scheduler)
# ----------------------------

def create_admin_monthly_subscriptions():
    """Create monthly subscriptions for all admins."""
    admins = Admin.objects.all()
    today = timezone.now().date()
    for admin in admins:
        if not Subscription.objects.filter(admin=admin, start_date__month=today.month).exists():
            Subscription.objects.create(
                admin=admin,
                start_date=today,
                end_date=today.replace(day=28)
            )
            print(f"[Service] Subscription created for {admin.username}.")


def update_admin_paid_status():
    """Deactivate expired subscriptions."""
    today = timezone.now().date()
    expired_subs = Subscription.objects.filter(end_date__lt=today, is_active=True)
    for sub in expired_subs:
        sub.is_active = False
        sub.save()
        print(f"[Service] Subscription expired for {sub.admin.username}.")
