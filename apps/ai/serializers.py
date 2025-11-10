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

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['chats']=AiChatSerializer(instance.chats,many=True).data
        return representation