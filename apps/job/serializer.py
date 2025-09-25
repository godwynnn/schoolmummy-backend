from rest_framework import serializers

from apps.academy.models import Campus, SchoolClass, School, Section, Session, Subject, Term
from apps.account.models import Plan
from apps.administrator.models import TeacherInvite
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import Teacher
from apps.job.models import Job, JobApplication
from apps.student.models import Report, Score, Student
from django.core.exceptions import ObjectDoesNotExist


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = (UserSerializer(instance.user,many=False).data)
        return representation


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ['name']
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return instance.name




class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = (UserSerializer(instance.user,many=False).data)
        return representation
    

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation
    

    
class JobApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['teacher'] = TeacherSerializer(instance.user,many=False).data
        return representation
    
class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['user'] = UserSerializer(instance.user,many=False).data
        except ObjectDoesNotExist:
            pass
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['applications'] = JobApplicationSerializer(JobApplication.objects.filter(job=instance),many=True).data
        return representation
        

class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['user'] = UserSerializer(instance.user,many=False).data
        except ObjectDoesNotExist:
            pass
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return representation
    

