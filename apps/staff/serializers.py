from rest_framework import serializers
from .models import *




class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        return data

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        return data


class StaffInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffInvite
        fields = "__all__"

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['school'] = SchoolSerializer(
            instance.school, many=False).data
        data['roles'] = RoleSerializer(instance.roles, many=True).data
        return data

