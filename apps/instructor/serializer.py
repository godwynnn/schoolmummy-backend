from rest_framework import serializers

from apps.academy.models import Campus, Class, School, Section
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.student.models import Student
from .models import Teacher,JoinRequest, TeacherCampusProfile, TeacherSchoolProfile


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # representation['school'] = (SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data)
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
            representation['current_class'] = ClassSerializer(Class.objects.get(id= representation['current_class']),many=False).data
        except Exception:
            pass
        try:
            representation.update(**UserSerializer(User.objects.get(id= instance.user.id),many=False).data)
        except Exception:
            pass
        return representation

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

class TeacherCampusProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['classes'] = ClassSerializer(instance.classes,many=True).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['students'] =StudentSerializer(Student.objects.filter(campus=instance.campus.id,current_class__in=instance.classes.all()),many=True).data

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
    
    
class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['school'] = SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data
        representation['campuses'] = TeacherCampusProfileSerializer(TeacherCampusProfile.objects.filter(is_deleted=False, teacher=instance.teacher.id,school=instance.school),many=True).data

        return representation


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        user = User.objects.get(id=instance.user.id)
        representation['first_name']=user.first_name
        representation['last_name'] = user.last_name
        representation['profiles'] = (TeacherSchoolProfile(School.objects.get(id=instance.school.id),many=False).data)
        return representation
    

class JoinRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = JoinRequest
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        user = User.objects.get(id=instance.user.id)
        representation['first_name']=user.first_name
        representation['last_name'] = user.last_name
        representation['school'] = (SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data)
        return representation
    

