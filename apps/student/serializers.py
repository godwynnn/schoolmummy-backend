from apps.instructor.models import TeacherClassProfile
from rest_framework import serializers
from django.db.models import Q
from apps.academy.models import MediaAsset, Module, School, Section, StudentClassProfile, StudentInvite, TestType
from apps.authentication.serializers import UserSerializer
from apps.classrooms.models import Assignment, AssignmentSubmission, Classroom
from .models import *





class MediaAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = MediaAsset
        fields = "__all__"

        
class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'


class ScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['subject'] = SubjectSerializer(instance.subject,many=False).data
        return representation
    

class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = '__all__'


class AcademicCycleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicCycle
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['session'] = SessionSerializer(instance.session,many=False).data
        return representation

class TestTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TestType
        fields = '__all__'



class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['test_types'] = TestTypeSerializer(TestType.objects.filter(school = instance),many=True).data
        return representation
    
class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['media'] = MediaAssetSerializer(instance.media, many=True).data
        return representation
    


class TeacherClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user).data
        representation['subjects'] = SubjectSerializer(
            instance.subjects, many=True).data
        return representation



class StudentClassProfilesSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)

        school_class = instance.school_class
        school = instance.school

        # Class data
        representation['school_class'] = SchoolClassSerializer(school_class).data

        # Multiple teachers (fully supported)
        teachers = (
            TeacherClassProfile.objects
            .filter(
                school_class=school_class,
                school=school,
                is_deleted=False
            )
            .select_related('user')  # optimization
        )
        representation['teachers'] = TeacherClassProfileSerializer(
            teachers, many=True
        ).data

        # Students (optimized fetch)
        student_user_ids = (
            StudentClassProfile.objects
            .filter(
                school_class=school_class,
                is_deleted=False,
                is_current=True
            ).exclude(user=instance.user)
            .values_list('user_id', flat=True)
        )

        students = User.objects.filter(id__in=student_user_ids)

        representation['students'] = UserSerializer(students, many=True).data
        representation['school'] = SchoolSerializer(instance.school).data
        representation['campus'] = CampusSerializer(instance.campus).data
        representation['modules_completed'] = ModuleSerializer(instance.modules_completed,many=True).data        

        return representation

    

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school'] = SchoolSerializer(instance.school,many=False).data        
        return representation
    
class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['scores'] = ScoreSerializer(instance.scores.exclude(Q(subject=None) | Q(total = None) | Q(is_published = False)).filter(~Q(user=None)),many=True).data
        representation['school_class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['classroom'] = ClassroomSerializer(instance.classroom,many=False).data
        # representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['academic_cycle'] = AcademicCycleSerializer(instance.academic_cycle,many=False).data
        # representation['str'] = f'{instance.school_class.name} {instance.academic_cycle.name}'
        return representation
    

class StudentInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentInvite
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(User.objects.get(
            email=instance.email), many=False).data if instance.email else None
        representation['school'] = SchoolSerializer(
            instance.school, many=False).data
        return representation
    

class StudentSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['class_profile'] = StudentClassProfilesSerializer( StudentClassProfile.objects.get(school = instance.school,user=instance.user, is_deleted = False),many=False).data
        except ObjectDoesNotExist:
            representation['class_profile'] = ''
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user']  = UserSerializer(instance.user,many=False).data

        return representation


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Applications
        fields = '__all__'

class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'

class ClassroomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classroom
        fields = '__all__'


class SchoolClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # try:
        #     representation['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        # except Exception:
        #     return representation
        return representation
    
class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation = representation
        try:
            representation['user']  = UserSerializer(instance.user,many=False).data
        except Exception:
            pass
        return representation

    # def create(self, validated_data):
        print(validated_data)
        user = UserSerializer(data=validated_data)
        if user.is_valid():
            user.save()
        return super().create(validated_data)
    


class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = "__all__"

        
    def to_representation(self, instance):
        request = self.context.get("request")
        # print(request.user)
        representation = super().to_representation(instance)
        representation['class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['subject'] = SubjectSerializer(instance.subject,many=False).data
        representation['submitted'] = AssignmentSubmission.objects.filter(assignment=instance, user = request.user).exists()
        representation['submissions'] = AssignmentSubmissionSerializer(AssignmentSubmission.objects.filter(assignment=instance,user=request.user).order_by('-date_time_added'), many=True).data
        representation['classroom'] = ClassroomSerializer(instance.classroom,).data

        return representation
    


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssignmentSubmission
        fields = "__all__"
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user).data 
        return representation
  


class PromotionHistorySerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student_school_profile.student.user.get_full_name", read_only=True)
    performed_by_name = serializers.CharField(source="performed_by.get_full_name", read_only=True)

    class Meta:
        model = PromotionHistory
        fields = "__all__"
