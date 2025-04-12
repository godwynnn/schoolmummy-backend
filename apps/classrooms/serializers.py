from rest_framework import serializers
from django.contrib.auth.models import AnonymousUser, User
from rest_framework.authtoken.models import Token

from apps.academy.models import Categories, Courses,Modules
from .models import *



class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Messages
        fields = '__all__'


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Modules
        fields = '__all__'


class ClassroomAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassroomAssignments
        fields = '__all__'
