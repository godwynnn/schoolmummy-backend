from rest_framework import serializers

from apps.academy.models import School, Section, TestType
from apps.authentication.serializers import UserSerializer
from apps.classrooms.models import Assignment, AssignmentSubmission, Classroom
from .models import *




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
        representation['scores'] = ScoreSerializer(instance.scores,many=True).data
        representation['class'] = SchoolClassSerializer(instance.student_class,many=False).data
        representation['campus'] = CampusSerializer(instance.student_school_profile.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.student_school_profile.campus.school,many=False).data
        representation['student'] = StudentSerializer(instance.student_school_profile.student,many=False).data
        representation['academic_cycle'] = AcademicCycleSerializer(instance.academic_cycle,many=False).data
        representation['str'] = f'{instance.student_class.name} {instance.academic_cycle.name}'
        return representation
    

class StudentSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['class'] = SchoolClassSerializer(instance.current_class,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.campus.school,many=False).data
        representation['student'] = StudentSerializer(instance.student,many=False).data
        try:
            representation['user']  = UserSerializer(instance.student.user,many=False).data
        except Exception:
            pass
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
        representation['class'] = SchoolClassSerializer(instance.classroom_class,many=False).data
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
