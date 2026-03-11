from datetime import timedelta
from apps.academy.serializers import AcademicCyleSerializer, BrandingSerializer, FacultySerializer, TestTypeSerializer
from apps.classrooms.serializers import ClassroomSerializer
from apps.student.serializers import AcademicCycleSerializer
from rest_framework import serializers
from django.utils import timezone
from apps.academy.models import AcademicCycle, Branding, Campus, Department, Faculty, Lesson, MediaAsset, Module, SchoolClass, School, Section, Session, StudentClassProfile, Subject, TeacherInvite, TestType, Topics
from apps.account.models import Plan, ProfessionalProfile
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.pay.models import Invoice
from apps.student.models import Report, Score, Student, StudentSchoolProfile
from .models import JoinRequest, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile,Contract,TeacherInvoice
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q
from apps.parents.serializers import ParentChildSerializer
from apps.parents.models import ParentChild
from apps.pay.serializers import InvoiceSerializer

class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['user'] = (UserSerializer(instance.user,many=False).data)
        data['branding'] = BrandingSerializer(Branding.objects.get_or_create(school=instance)[0]).data

        # data['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(school=instance.id,is_deleted=False),many=True).data
        plans = Plan.objects.filter(user=instance.user).order_by('date_time_added')
        data['classes'] = SchoolClassSerializer(
            SchoolClass.objects.filter(school = instance), many=True).data
        data['faculties'] = FacultySerializer(
            Faculty.objects.filter(school = instance), many=True).data
        data['departments'] = DepartmentSerializer(
            Department.objects.filter(school = instance), many=True).data
        data['subjects'] = SubjectSerializer(
            instance.subjects, many=True).data
        data['test_types'] = TestTypeSerializer(
            TestType.objects.filter(school=instance), many=True).data
        data['sessions'] = SessionSerializer(Session.objects.filter(
            school=instance).order_by('-start_year'), many=True).data
        data['academic_cycles'] = AcademicCyleSerializer(
            AcademicCycle.objects.filter(session__school=instance), many=True).data
        plan=False
        if plans:
            plan = plans.last()
            plan = PlanSerializer(plan,many=False).data
        else:
            plan = {'name':'free'}
        data['plan'] = plan
        seven_days_ago = timezone.now().date() - timedelta(days=7)
        data['unpaid_invoices'] = Invoice.objects.filter(
            user=instance.user,
            expiry_date__lte=seven_days_ago
        ).filter(
            Q(payment__is_paid=False) | Q(payment=None)
        ).exists()
        return data
    

class TeacherInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherInvite
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['user'] = UserSerializer( User.objects.get(email = instance.email),many=False).data if instance.email else None
        data['school'] = SchoolSerializer(instance.school,many=False).data
        return data
    
class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'



class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data = data
        try:
            data['school_class'] = SchoolClassSerializer(SchoolClass.objects.get(id= data['school_class']),many=False).data
        except Exception:
            pass
        try:
            data['user'] =UserSerializer(User.objects.get(id= instance.user),many=False).data
        except Exception:
            pass
        return data


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['sections'] = SectionSerializer(instance.sections,many=True).data
        return data
    

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'


class StudentClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data
        data['user'] = UserSerializer(instance.user).data
        data['school'] = SchoolSerializer(instance.school,many=False).data

        return data
    
        
class TeacherClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data
        data['campus'] = CampusSerializer(instance.campus,many=False).data
        data['school'] = SchoolSerializer(instance.school,many=False).data
        data['user'] = UserSerializer(instance.user,many=False).data
        # data['reports'] = ReportSerializer(Report.objects.filter(school_class=instance.school_class, school = instance.school),many=True).data
        data['subjects'] = SubjectSerializer(instance.subjects,many=True).data
    
        # data['students'] = StudentClassProfileSerializer(StudentClassProfile.objects.filter(school=instance.school, school_class=instance.school_class, is_deleted=False),many=True).data
        # teacher_user_ids = (
        #     TeacherClassProfile.objects
        #     .filter(
        #         school_class=instance.school_class,
        #         school = instance.school,
        #         is_deleted=False,
        #     ).exclude(user=instance.user)
        #     .values_list('user_id', flat=True)
        # )

        # teachers = User.objects.filter(id__in=teacher_user_ids)

        # data['teachers'] = UserSerializer(teachers, many=True).data
        return data
    

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'


class StudentSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSchoolProfile
        fields = '__all__'
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['campus'] = CampusSerializer(instance.campus,many=False).data
        data['school'] = SchoolSerializer(instance.school,many=False).data
        data['user'] = UserSerializer(instance.user,many=False).data
        data['department'] = DepartmentSerializer(instance.department).data
        data['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data if instance.school_class else None
        data['class_profile'] = StudentClassProfileSerializer(StudentClassProfile.objects.get(user = instance.user,school=instance.school,is_deleted=False)).data
        # data['reports'] = ReportSerializer(Report.objects.filter(user=instance.user, school = instance.school),many=True).data
        return data

class TeacherCampusProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'


    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(campus = instance.campus.id,is_deleted=False,user=instance.user),many=True).data
        data['campus'] = CampusSerializer(instance.campus,many=False).data
        data['school'] = SchoolSerializer(instance.school,many=False).data
        data['user'] = UserSerializer(instance.user,many=False).data
        # data['teacher'] = TeacherSerializer(instance.user,many=False).data
        data['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(campus=instance.campus.id,is_deleted=False),many=True).data
        if instance.is_admin:
            teachers = [] 
            campus_teachers = TeacherCampusProfile.objects.filter(campus= instance.campus.id,is_deleted= False).exclude(id=instance.user)
            for campus_teacher in campus_teachers:
                teachers.append(campus_teacher.user)
            data['teachers'] = UserSerializer(teachers,many=True).data
        return data

   

class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['media'] = MediaAssetSerializer(instance.media, many=True).data
        return data
    


class MediaAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaAsset
        fields = "__all__"


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topics
        fields = "__all__"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['media'] = MediaAssetSerializer(instance.media, many=True).data
        data['modules'] = ModuleSerializer(instance.modules,many=True).data        
        return data
    


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['topics'] = TopicSerializer(instance.topics,many=True).data     
        data['media'] = MediaAssetSerializer(instance.media, many=True).data
        return data
    


class SchoolClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data['lessons'] = LessonSerializer(
            instance.lessons.all(), many=True
        ).data
        # try:
        #     data['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        # except Exception:
        #     return data
        return data

class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = '__all__'

    
class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'


    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['school'] = SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data
        # data['campuses'] = CampusSerializer(Campus.objects.filter(school=instance.school),many=True).data
        # data['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(user=instance.user,school = instance.school, is_deleted = False), many=True).data
        # data['campus_profiles'] = TeacherCampusProfileSerializer(TeacherCampusProfile.objects.filter(user=instance.user,school=instance.school, is_deleted=False),many=True).data    
        data['user'] = UserSerializer(instance.user,many=False).data

        return data


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = '__all__'


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['scores'] = ScoreSerializer(instance.scores.exclude(Q(subject=None) | Q(total = None) | Q(is_published = False)).filter(~Q(user=None)),many=True).data
        data['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data
        data['classroom'] = ClassroomSerializer(instance.classroom,many=False).data
        # data['campus'] = CampusSerializer(instance.campus,many=False).data
        data['school'] = SchoolSerializer(instance.school,many=False).data
        data['user'] = UserSerializer(instance.user,many=False).data
        data['academic_cycle'] = AcademicCycleSerializer(instance.academic_cycle,many=False).data
        return data
    

class ProfessionalProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfessionalProfile
        fields = '__all__'


    def to_representation(self, instance):
        data = super().to_representation(instance)
        try:
            data['user'] = UserSerializer(instance.user,many=False).data
        except ObjectDoesNotExist:
            pass
        data['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return data
    

class JoinRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = JoinRequest
        fields = '__all__'


    def to_representation(self, instance):
        data = super().to_representation(instance)
        user = User.objects.get(id=instance.user)
        data['first_name']=user.first_name
        data['last_name'] = user.last_name
        data['school'] = (SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data)
        return data
    


class ScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['subject'] = SubjectSerializer(instance.subject,many=False).data
        # data['student'] = StudentSchoolProfileSerializer(instance.student_school_profile,many=False).data if instance.student_school_profile else None
        data['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data if instance.school_class else None
        data['user'] = UserSerializer(instance.user).data if instance.user else None
        data['academic_cycle'] = AcademicCycleSerializer(instance.academic_cycle,many=False).data
        return data

class ContractSerializer(serializers.ModelSerializer):
    class Meta:
        model=Contract
        fields='__all__'
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['child'] = UserSerializer(instance.child,many=False).data if instance.child else None
        data['parent'] = UserSerializer(instance.parent,many=False).data if instance.parent else None
        data['teacher'] = UserSerializer(instance.teacher,many=False).data if instance.teacher else None
        data['invoice'] = InvoiceSerializer(instance.invoice,many=False).data if instance.invoice else None
        try:
            data['invoices']=TeacherInvoiceSerializer(TeacherInvoice.objects.filter(contract=instance),many=True).data
        except TeacherInvoice.DoesNotExist:
            data['invoices']=None
        return data
    


class TeacherInvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model=TeacherInvoice
        fields='__all__'
        depth = 2

    # def to_representation(self, instance):
    #     data = super().to_representation(instance)
    #     data['contract'] = ContractSerializer(instance.contract,many=False).data if instance.contract else None

    #     return data