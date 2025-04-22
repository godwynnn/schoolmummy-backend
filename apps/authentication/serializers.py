from rest_framework import serializers
from apps.academy.models import Class, Section
from apps.authentication.models import Profile, Security, User
from rest_framework.authtoken.models import Token
from knox.models import AuthToken
from django.core.exceptions import ObjectDoesNotExist

from apps.student.models import Student

class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'


class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        print(instance.id)
        try:
            representation['section'] = SectionSerializer(Section.objects.get(id= instance.section),many=False).data
        except Exception as e :
            pass
            # print(e)
        return representation
   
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

    # def create(self, validated_data):

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('email', 'password','id','first_name','gender', 'last_name','username','is_active','phone_number','date_of_birth','is_superuser')
        extra_kwargs = {'password': {'write_only': True},}

    def create(self, validated_data):
        user = User.objects.create(**validated_data)
        user.set_password(validated_data['password'].strip())
        user.save()
        if user.is_superuser:
            pass
        else:
                profile = Profile.objects.get_or_create(user=user)
        return user

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        profile = Profile.objects.get(user=instance.id)
        serialized_profile = ProfileSerializer(profile,many=False).data
        serialized_profile.update(representation)
        if profile.is_student:
            student = StudentSerializer(Student.objects.get(user=instance.id),many=False).data
            serialized_profile.update(**student)
        print(serialized_profile)
        return serialized_profile
    

class SecuritySerializer(serializers.ModelSerializer):
    class Meta:
        model = Security
        fields = '__all__'

    
class UserTwoFactorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('password',)


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model=Profile
        fields='__all__'



class VerificationSerializer(serializers.ModelSerializer):
    class Meta:
        model=Profile
        fields='__all__'