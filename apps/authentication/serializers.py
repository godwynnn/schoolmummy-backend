from rest_framework import serializers
from apps.academy.models import SchoolClass, Section
from apps.account.models import ProfessionalProfile
from apps.authentication.models import DeletedUser, Profile, Security, User

from apps.student.models import Student

class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'


class SchoolClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # try:
        #     representation['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        # except Exception as e :
        #     print(e)
        return representation
   
class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation = representation
        try:
            representation['current_class'] = SchoolClassSerializer(SchoolClass.objects.get(id= representation['current_class']),many=False).data
        except Exception as e:
            print(e)
        return representation

    # def create(self, validated_data):
    

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('email', 'password','id','first_name','gender', 'last_name','username','is_active','phone_number','date_of_birth','is_superuser','avatar')
        extra_kwargs = {'password': {'write_only': True},}

    def create(self, validated_data):
        user = User.objects.create(**validated_data)
        user.set_password(validated_data['password'].strip())
        user.save()
        if user.is_superuser:
            pass
        else:
                pass
                # profile = Profile.objects.get_or_create(user=user)
        return user

    def to_representation(self, instance):
        try:
            representation = super().to_representation(instance)
            representation['username'] = ProfessionalProfile.objects.get_or_create(user = instance)[0].username
            # try:
            #     profile = Profile.objects.get(user=instance, is_deleted = False)
            # except Exception as e:
            #     print(instance.email)
            #     print('Another error')
            # serialized_profile = ProfileSerializer(profile,many=False).data
            # if profile.is_student:
            #     try:
            #         student = StudentSerializer(Student.objects.get(user=instance),many=False).data
            #         serialized_profile.update(**student)
            #     except Exception as e:
            #         print('More errors')
            # serialized_profile.update(**representation)
            return representation
        except Exception as e:
            print(e)
            print('New error')
        return {}
    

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


class DeletedUserSerializer(serializers.ModelSerializer):
    class Meta:
        model= DeletedUser
        fields='__all__'



class VerificationSerializer(serializers.ModelSerializer):
    class Meta:
        model=Profile
        fields='__all__'