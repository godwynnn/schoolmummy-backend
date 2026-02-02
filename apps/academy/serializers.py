from apps.classrooms.models import Classroom
from apps.student.serializers import AcademicCycleSerializer
from rest_framework import serializers

from apps.academy.models import Campus, Feedback, PromotionRule, School, SchoolClass, Section, Session, Subject
from apps.account.models import Plan, ProfessionalProfile
from apps.account.serializers import ProfessionalProfileSerializer
from apps.administrator.serializers import PlanSerializer
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.pay.models import Invoice
from apps.student.models import PromotionHistory, Report, Score, Student, StudentSchoolProfile
from .models import AcademicCycle, Branding, Department, Faculty, Lesson, MediaAsset, Module, StudentClassProfile, TeacherInvite, TestType, Topics, Organization
from django.db.models import Q
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from datetime import timedelta



class ClassroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classroom
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)

        # Basic related fields
        representation['class'] = SchoolClassSerializer(
            instance.school_class, many=False
        ).data if instance.school_class else None

        representation['campus'] = CampusSerializer(
            instance.campus, many=False
        ).data if instance.campus else None

        representation['school'] = SchoolSerializer(
            instance.school, many=False
        ).data if instance.school else None

        representation['participants'] = UserSerializer(
            instance.participants.all(), many=True
        ).data

        representation['admins'] = UserSerializer(
            instance.admins.all(), many=True
        ).data

        representation['lessons'] = LessonSerializer(
            instance.lessons.all(), many=True
        ).data

        representation['user'] = UserSerializer(
            instance.user, many=False
        ).data if instance.user else None

        # ➕ ADD: Student & Teacher Classes Related to This Classroom
        school_class_profiles = StudentClassProfile.objects.filter(
            school_class=instance.school_class,
            is_deleted=False, is_current=True,
        )
        representation['students'] = StudentClassProfileSerializer(
            school_class_profiles, many=True
        ).data

        teacher_classes = TeacherClassProfile.objects.filter(
            school_class=instance.school_class,
            is_deleted=False
        )
        representation['teachers'] = TeacherClassProfileSerializer(
            teacher_classes, many=True
        ).data

        return representation


class TeacherInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherInvite
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(User.objects.get(
            email=instance.email), many=False).data if instance.email else None
        representation['school'] = SchoolSerializer(
            instance.school, many=False).data
        return representation


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation = representation
        try:
            representation['user'] = UserSerializer(
                instance.user, many=False).data
        except Exception:
            pass
        return representation


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation = representation
        try:
            representation['school_class'] = SchoolClassSerializer(
                instance.school_class, many=False).data
        except Exception:
            pass
        try:
            representation['user'] = UserSerializer(instance.user).data
        except Exception:
            pass
        return representation


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'


class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'


class TestTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestType
        fields = '__all__'


class ScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['subject'] = SubjectSerializer(
            instance.subject, many=False).data
        representation['student'] = StudentSchoolProfileSerializer(
            instance.student_school_profile, many=False).data if instance.student_school_profile else None
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data if instance.school_class else None
        user = User.objects.get(
            id=instance.student_school_profile.student.user.id) if instance.student_school_profile else None
        representation['first_name'] = user.first_name
        representation['last_name'] = user.last_name
        return representation


class ScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['subject'] = SubjectSerializer(
            instance.subject, many=False).data
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data if instance.school_class else None
        representation['user'] = UserSerializer(
            instance.user).data if instance.user else None
        representation['academic_cycle'] = AcademicCycleSerializer(
            instance.academic_cycle, many=False).data
        return representation


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['scores'] = ScoreSerializer(instance.scores.exclude(
            Q(subject=None) | Q(total=None) | Q(is_published=False)).filter(~Q(user=None)), many=True).data
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data
        representation['classroom'] = ClassroomSerializer(
            instance.classroom, many=False).data
        # representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(
            instance.school, many=False).data
        representation['user'] = UserSerializer(instance.user, many=False).data
        representation['academic_cycle'] = AcademicCycleSerializer(
            instance.academic_cycle, many=False).data
        return representation


class AcademicCyleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicCycle
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['session'] = SessionSerializer(
            instance.session, many=False).data
        return representation


class TeacherCampusProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user).data
        try:
            representation['campus'] = CampusSerializer(instance.campus,many=False).data if instance.campus else False
            representation['teacher_class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(campus=instance.campus,
                                                                                                                        user=instance.user, is_deleted=False), many=True).data
        except Exception:
            pass
        return representation


class SchoolClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation


class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model = Faculty
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['faculty'] = FacultySerializer(instance.faculty).data
        return representation


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation


class TeacherClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data
        representation['subjects'] = SubjectSerializer(
            instance.subjects, many=True).data
        representation['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(
            campus=instance.campus, school_class=instance.school_class, is_deleted=False), many=True).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data if instance.campus else False
        representation['user'] = UserSerializer(instance.user,many=False).data

        return representation


class StudentClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data
        representation['user'] = UserSerializer(instance.user).data
        representation['campus'] = CampusSerializer(instance.campus).data
        representation['modules_completed'] = ModuleSerializer(instance.modules_completed,many=True).data      
        return representation


class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user, many=False).data
        # representation['school'] =SchoolSerializer(instance.school,many=False).data
        # representation['campuses'] =CampusSerializer(instance.campuses,many=True).data
        try:
            representation['professional_profile'] = ProfessionalProfileSerializer(
                ProfessionalProfile.objects.get(user=instance.user), many=False).data
        except Exception:
            representation['professional_profile'] = False
        representation['teacher_class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(school=instance.school,
                                                                                                                    user=instance.user, is_deleted=False),
                                                                                 many=True).data
        representation['teacher_campus_profiles'] = TeacherCampusProfileSerializer(TeacherCampusProfile.objects.filter(
            user=instance.user, school=instance.school, is_deleted=False), many=True).data
        subjects = []
        for teacher_class in representation['teacher_class_profiles']:
            for subject in teacher_class['subjects']:
                if subject['name'] not in subjects:
                    subjects.append(subject['name'])
        representation['subjects'] = subjects
        return representation


class StudentSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['campus'] = CampusSerializer(instance.campus,many=False).data
        except Exception:
            representation['campus'] = None
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(
            instance.user, many=False).data
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data if instance.school_class else None
        try:
            representation['class_profile'] = StudentClassProfileSerializer(
                StudentClassProfile.objects.get(user= instance.user,school=instance.school, is_deleted=False)).data
        except ObjectDoesNotExist:
            representation['class_profile'] = False
        representation['department'] = DepartmentSerializer(
            instance.department,).data
        return representation


class SchoolClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['classes'] = SchoolClassSerializer(
            SchoolClass.objects.filter(school=instance), many=True).data
        representation['campus_admins'] =TeacherCampusProfileSerializer(TeacherCampusProfile.objects.filter(school = instance,is_admin = True), many=True).data
        representation['school_admins'] = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(school = instance,is_admin = True), many=True).data
        representation['faculties'] = FacultySerializer(
            Faculty.objects.filter(school=instance), many=True).data
        representation['departments'] = DepartmentSerializer(
            Department.objects.filter(school=instance), many=True).data
        representation['subjects'] = SubjectSerializer(
            instance.subjects, many=True).data
        representation['test_types'] = TestTypeSerializer(
            TestType.objects.filter(school=instance), many=True).data
        representation['sessions'] = SessionSerializer(Session.objects.filter(
            school=instance).order_by('-start_year'), many=True).data
        representation['academic_cycles'] = AcademicCyleSerializer(
            AcademicCycle.objects.filter(session__school=instance), many=True).data
        representation['user'] = (
            UserSerializer(instance.user, many=False).data)
        representation['branding'] = BrandingSerializer(Branding.objects.get_or_create(school=instance)[0]).data
        try:
            plan = Plan.objects.get(user=instance.user, is_active = True)
        except ObjectDoesNotExist:
            plan={'name':'free'}
        plan = PlanSerializer(plan,many=False).data
        seven_days_ago = timezone.now().date() - timedelta(days=7)
        representation['plan'] = plan
        representation["unpaid_invoices"] = Invoice.objects.filter(
            user=instance.user,
            items__item_type="subscription",
            items__expiry_date__lt=seven_days_ago,
            items__is_paid=False,
        ).filter(
            Q(payment__is_paid=False) | Q(payment=None)
        ).distinct().exists()
        return representation


class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user, many=False).data
        return representation


class PromotionHistorySerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source="student_school_profile.student.user.get_full_name", read_only=True)
    performed_by_name = serializers.CharField(
        source="performed_by.get_full_name", read_only=True)

    class Meta:
        model = PromotionHistory
        fields = "__all__"


class ManualPromotionSerializer(serializers.Serializer):
    student_ids = serializers.ListField(child=serializers.IntegerField())
    next_class_id = serializers.IntegerField(required=False)
    repeat = serializers.BooleanField(default=False)
    reason = serializers.CharField(required=False, allow_blank=True)


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = "__all__"


class PromotionRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromotionRule
        fields = "__all__"


class MediaAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaAsset
        fields = "__all__"


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topics
        fields = "__all__"

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['media'] = MediaAssetSerializer(
            instance.media, many=True).data
        return representation


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = "__all__"
        extra_kwargs = {'id': {'write_only': False}}


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['media'] = MediaAssetSerializer(
            instance.media, many=True).data
        return representation


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['topics'] = TopicSerializer(
            instance.topics, many=True).data
        representation['media'] = MediaAssetSerializer(
            instance.media, many=True).data
        return representation


class MediaAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaAsset
        fields = "__all__"


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topics
        fields = "__all__"

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['media'] = MediaAssetSerializer(
            instance.media, many=True).data
        representation['modules'] = ModuleSerializer(
            instance.modules, many=True).data
        return representation


class BrandingSerializer(serializers.ModelSerializer):
    facilities = serializers.PrimaryKeyRelatedField(
        queryset=MediaAsset.objects.all(),
        many=True,
        required=False
    )
    gallery = serializers.PrimaryKeyRelatedField(
        queryset=MediaAsset.objects.all(),
        many=True,
        required=False
    )


    class Meta:
        model = Branding
        fields = "__all__"


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['logo'] = MediaAssetSerializer(instance.logo).data  if instance.logo else False
        representation['hero_image'] = MediaAssetSerializer(instance.hero_image).data if instance.hero_image else False
        representation['facilities'] = MediaAssetSerializer(instance.facilities, many=True).data  if instance.facilities else False
        representation['gallery'] = MediaAssetSerializer(instance.gallery, many=True).data  if instance.gallery else False
        return representation