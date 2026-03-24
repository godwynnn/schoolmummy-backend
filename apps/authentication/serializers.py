from apps.base.models import AccountDetail
from rest_framework import serializers
from apps.academy.models import SchoolClass, Section
from apps.account.models import ProfessionalProfile
from apps.authentication.models import DeletedUser, Profile, Security, User

from apps.student.models import Student
from .models import Address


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
            representation['school_class'] = SchoolClassSerializer(SchoolClass.objects.get(id= representation['school_class']),many=False).data
        except Exception as e:
            print(e)
        return representation

    # def create(self, validated_data):
    

class AccountDetailserializer(serializers.ModelSerializer):
    class Meta:
        model = AccountDetail
        fields = '__all__'

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('email', 'password','id','first_name','gender','public_id','has_taken_onboard_next_step','has_selected_plan', 'last_name','username','is_active','phone_number','date_of_birth','is_superuser','avatar')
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
        from apps.parents.models import ParentChild
        from apps.parents.serializers import ParentChildSerializer
        representation = super().to_representation(instance)
        
        # representation['parent_child'] =ParentChild.objects.filter(parent=instance).values()
            
        
        try:
            representation['account_detail'] = AccountDetailserializer(instance.account_detail).data
        except Exception:
            representation['account_detail'] = False

        try:
            profile = ProfessionalProfile.objects.filter(user=instance).first()
            representation['username'] = profile.username if profile else None
            
            try:
                representation['address']=AddressSerializer(Address.objects.get(user=instance)).data
            except Address.DoesNotExist:
                representation['address']=None
                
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


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model=Address
        fields='__all__'