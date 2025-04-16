from rest_framework import serializers

from apps.administrator.models import AdminPlan



class AdminPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminPlan
        fields = '__all__'
