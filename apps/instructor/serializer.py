from apps.academy.serializers import AcademicCyleSerializer, FacultySerializer, TestTypeSerializer
from apps.classrooms.serializers import ClassroomSerializer
from apps.student.serializers import AcademicCycleSerializer
from rest_framework import serializers
from django.utils import timezone
from apps.academy.models import AcademicCycle, Campus, Department, Faculty, Lesson, MediaAsset, Module, SchoolClass, School, Section, Session, StudentClassProfile, Subject, TeacherInvite, TestType, Topics
from apps.account.models import Plan, ProfessionalProfile
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.pay.models import Invoice
from apps.student.models import Report, Score, Student, StudentSchoolProfile
from .models import JoinRequest, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q

class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = (UserSerializer(instance.user,many=False).data)
        # representation['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(school=instance.id,is_deleted=False),many=True).data
        plans = Plan.objects.filter(user=instance.user).order_by('date_time_added')
        representation['classes'] = SchoolClassSerializer(
            SchoolClass.objects.filter(school = instance), many=True).data
        representation['faculties'] = FacultySerializer(
            Faculty.objects.filter(school = instance), many=True).data
        representation['departments'] = DepartmentSerializer(
            Department.objects.filter(school = instance), many=True).data
        representation['subjects'] = SubjectSerializer(
            instance.subjects, many=True).data
        representation['test_types'] = TestTypeSerializer(
            TestType.objects.filter(school=instance), many=True).data
        representation['sessions'] = SessionSerializer(Session.objects.filter(
            school=instance).order_by('-start_year'), many=True).data
        representation['academic_cycles'] = AcademicCyleSerializer(
            AcademicCycle.objects.filter(session__school=instance), many=True).data
        plan=False
        if plans:
            plan = plans.last()
            plan = PlanSerializer(plan,many=False).data
        representation['plan'] = plan
        representation['unpaid_invoices'] = Invoice.objects.filter(user=instance.user,expiry_date__lte=timezone.now().date()).filter(Q(payment__is_paid = False) | Q(payment=None)).exists()
        return representation
    

class TeacherInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherInvite
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer( User.objects.get(email = instance.email),many=False).data if instance.email else None
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        return representation
    
class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'



class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation = representation
        try:
            representation['school_class'] = SchoolClassSerializer(SchoolClass.objects.get(id= representation['school_class']),many=False).data
        except Exception:
            pass
        try:
            representation['user'] =UserSerializer(User.objects.get(id= instance.user),many=False).data
        except Exception:
            pass
        return representation


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['sections'] = SectionSerializer(instance.sections,many=True).data
        return representation
    

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'


class StudentClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school_class'] = SchoolClassSerializer(
            instance.school_class, many=False).data
        representation['user'] = UserSerializer(instance.user).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data

        return representation
    
        
class TeacherClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        # representation['reports'] = ReportSerializer(Report.objects.filter(school_class=instance.school_class, school = instance.school),many=True).data
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
    
        # representation['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(school=instance.school,is_deleted=False),many=True).data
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

        # representation['teachers'] = UserSerializer(teachers, many=True).data
        return representation
    

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'


class StudentSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSchoolProfile
        fields = '__all__'
    
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['student'] = StudentSerializer(instance.student,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['department'] = DepartmentSerializer(instance.department).data
        representation['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data if instance.school_class else None
        representation['class_profile'] = StudentClassProfileSerializer(StudentClassProfile.objects.get(user = instance.user,school=instance.school,is_deleted=False)).data
        # representation['reports'] = ReportSerializer(Report.objects.filter(user=instance.user, school = instance.school),many=True).data
        return representation

class TeacherCampusProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(campus = instance.campus.id,is_deleted=False,user=instance.user),many=True).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        # representation['teacher'] = TeacherSerializer(instance.user,many=False).data
        representation['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(campus=instance.campus.id,is_deleted=False),many=True).data
        if instance.is_admin:
            teachers = [] 
            campus_teachers = TeacherCampusProfile.objects.filter(campus= instance.campus.id,is_deleted= False).exclude(id=instance.user)
            for campus_teacher in campus_teachers:
                teachers.append(campus_teacher.user)
            representation['teachers'] = UserSerializer(teachers,many=True).data
        return representation

   

class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['media'] = MediaAssetSerializer(instance.media, many=True).data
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
        representation['media'] = MediaAssetSerializer(instance.media, many=True).data
        representation['modules'] = ModuleSerializer(instance.modules,many=True).data        
        return representation
    


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['topics'] = TopicSerializer(instance.topics,many=True).data     
        representation['media'] = MediaAssetSerializer(instance.media, many=True).data
        return representation
    


class SchoolClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)

        representation['lessons'] = LessonSerializer(
            instance.lessons.all(), many=True
        ).data
        # try:
        #     representation['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        # except Exception:
        #     return representation
        return representation

class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = '__all__'

    
class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school'] = SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data
        # representation['campuses'] = CampusSerializer(Campus.objects.filter(school=instance.school),many=True).data
        # representation['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(user=instance.user,school = instance.school, is_deleted = False), many=True).data
        representation['campus_profiles'] = TeacherCampusProfileSerializer(TeacherCampusProfile.objects.filter(user=instance.user,school=instance.school, is_deleted=False),many=True).data    
        representation['user'] = UserSerializer(instance.user,many=False).data

        return representation


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = '__all__'


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['scores'] = ScoreSerializer(instance.scores.exclude(Q(subject=None) | Q(total = None) | Q(is_published = False)),many=True).data
        representation['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['classroom'] = ClassroomSerializer(instance.classroom,many=False).data
        # representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['academic_cycle'] = AcademicCycleSerializer(instance.academic_cycle,many=False).data
        return representation
    

class ProfessionalProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfessionalProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['user'] = UserSerializer(instance.user,many=False).data
        except ObjectDoesNotExist:
            pass
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return representation
    

class JoinRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = JoinRequest
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        user = User.objects.get(id=instance.user)
        representation['first_name']=user.first_name
        representation['last_name'] = user.last_name
        representation['school'] = (SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data)
        return representation
    


class ScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['subject'] = SubjectSerializer(instance.subject,many=False).data
        representation['student'] = StudentSchoolProfileSerializer(instance.student_school_profile,many=False).data if instance.student_school_profile else None
        representation['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data if instance.school_class else None
        user = UserSerializer(instance.student_school_profile.user).data if instance.student_school_profile.user else None
        representation['user'] = UserSerializer(instance.student_school_profile.user).data if instance.student_school_profile.user else None
        representation['academic_cycle'] = AcademicCycleSerializer(instance.academic_cycle,many=False).data

        # representation['first_name']=user.first_name
        # representation['last_name'] = user.last_name
        return representation

  
    