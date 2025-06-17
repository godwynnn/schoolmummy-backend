from rest_framework import serializers

from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from .models import *
from django.core.exceptions import ObjectDoesNotExist


class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Status
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        return representation


class SpaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Space
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['statuses'] = StatusSerializer(instance.statuses,many=True).data
        return representation



