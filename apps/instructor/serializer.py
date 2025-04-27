from rest_framework import serializers

from apps.academy.models import School
from apps.academy.serializers import SchoolSerializer
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from .models import Teacher,JoinRequest


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'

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
