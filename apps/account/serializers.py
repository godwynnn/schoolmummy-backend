from rest_framework import serializers

from apps.academy.models import Subject
from apps.account.models import Plan, ProfessionalProfile
from apps.authentication.serializers import UserSerializer
from apps.parents.models import ParentChild



class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'

        
class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = '__all__'


class ProfessionalProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfessionalProfile
        fields = '__all__'


    def to_representation(self, instance):
        from apps.parents.serializers import ParentChildSerializer
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        
        return representation
    