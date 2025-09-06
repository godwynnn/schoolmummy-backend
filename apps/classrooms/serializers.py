from rest_framework import serializers
from django.contrib.auth.models import AnonymousUser, User
from rest_framework.authtoken.models import Token

from apps.academy.models import Categories, Courses,Modules, Section
from apps.authentication.models import Profile
from apps.authentication.serializers import UserSerializer
from apps.student.models import Student
from .models import *


class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school'] = SchoolSerializer(instance.school,many=False).data        
        return representation
    

class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        except Exception:
            return representation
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
        representation['class'] = ClassSerializer(instance.classroom_class,many=False).data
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
    

class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Modules
        fields = '__all__'


class ClassroomAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassroomAssignments
        fields = '__all__'
