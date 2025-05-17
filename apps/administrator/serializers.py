from rest_framework import serializers

from apps.administrator.models import AdminPlan, ChosenPlan
from apps.student.models import ResultPin



class AdminPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminPlan
        fields = '__all__'


class ResultPinSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResultPin
        fields = '__all__'


class AdminChosenPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChosenPlan
        fields = '__all__'

    # def to_representation(self, instance):
    #     representation = super().to_representation(instance)
    #     return representation