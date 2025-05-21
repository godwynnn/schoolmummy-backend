from rest_framework import serializers

from apps.administrator.models import AdminPlan, TeacherInvite
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import Teacher, TeacherSchoolProfile
from apps.student.models import ResultPin



class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        return representation
    

class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.teacher.user,many=False).data
        return representation
    

class TeacherInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherInvite
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        return representation

class ResultPinSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResultPin
        fields = '__all__'
