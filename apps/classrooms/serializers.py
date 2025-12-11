from apps.instructor.models import TeacherClassProfile
from rest_framework import serializers
from apps.academy.models import MediaAsset, Section, StudentClassProfile
from apps.academy.serializers import SubjectSerializer,SchoolSerializer
from apps.authentication.models import Profile
from apps.authentication.serializers import UserSerializer
from apps.student.models import Student
from .models import *


class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'


# class SchoolSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = School
#         fields = '__all__'


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['media'] = MediaAssetSerializer(instance.media, many=True).data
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
    

    
class ClassroomProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentClassroomProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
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
    
    
class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Messages
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['sender']  = UserSerializer(instance.sender,many=False).data
        profile = Profile.objects.get(user=instance.sender)

        if profile.is_student:
            student = Student.objects.get(user=instance.sender)
            representation['student']  = StudentSerializer(student,many=False).data
            representation['is_student'] = True
            representation['avatar'] = student.passport_photograph.url
        elif profile.is_teacher:
            representation['is_teacher'] = True
            try:
                representation['avatar'] =Profile.objects.get(user = instance.sender).avatar.url
            except ValueError:
                pass
        try:
            representation['user']  = UserSerializer(instance.sender,many=False).data
        except Exception:
            pass
        return representation
    

class StudentClassProfileSerializer(serializers.ModelSerializer):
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
    
class TeacherClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return representation
    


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
            is_deleted=False,is_current = True,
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

  

class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    is_latest = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentSubmission
        fields = "__all__"

    def get_is_latest(self, obj):
        return obj.is_latest()

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user).data
        representation['class'] = SchoolClassSerializer(instance.school_class,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        return representation
    

class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = "__all__"
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        if instance.school_class:
            representation['class'] = SchoolClassSerializer(instance.school_class).data
        if instance.campus:
            representation['campus'] = CampusSerializer(instance.campus).data
        if instance.school:
            representation['school'] = SchoolSerializer(instance.school).data
        representation['subject'] = SubjectSerializer(instance.subject,).data
        representation['classroom'] = ClassroomSerializer(instance.classroom,).data
        representation['submissions'] = AssignmentSubmissionSerializer(AssignmentSubmission.objects.filter(assignment = instance).order_by('-date_time_added'),many=True).data
        return representation
  