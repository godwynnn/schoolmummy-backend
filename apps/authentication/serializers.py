from rest_framework import serializers
from apps.authentication.models import Profile, Security, User
from rest_framework.authtoken.models import Token
from knox.models import AuthToken
from django.core.exceptions import ObjectDoesNotExist


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('email', 'password','id','first_name','last_name','username','is_active','phone_number','date_of_birth','is_superuser')
        extra_kwargs = {'password': {'write_only': True},}

    def create(self, validated_data):
        user = User.objects.create(**validated_data)
        user.set_password(validated_data['password'].strip())
        user.save()
        if user.is_superuser:
            pass
        else:
            try:
                profile = Profile.objects.get(user=user)
            except ObjectDoesNotExist:
                profile = Profile.objects.create(user=user)

        return user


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