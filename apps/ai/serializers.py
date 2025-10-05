from rest_framework import serializers
from .models import *

class AiChatSerializer(serializers.ModelSerializer):
    class Meta:
        model=AIChat
        fields='__all__'

class AllChatSerializer(serializers.ModelSerializer):
    class Meta:
        model=AllAiChats
        fields='__all__'