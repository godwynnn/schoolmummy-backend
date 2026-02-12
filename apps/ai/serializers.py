from rest_framework import serializers
from .models import *

# class AiChatSerializer(serializers.ModelSerializer):
#     class Meta:
#         model=AIChat
#         fields='__all__'

# class AllChatSerializer(serializers.ModelSerializer):
#     class Meta:
#         model=AllAiChats
#         fields='__all__'

#     def to_representation(self, instance):
#         representation = super().to_representation(instance)
#         representation['chats']=AiChatSerializer(instance.chats,many=True).data
#         return representation
    


class ChatSerializer(serializers.ModelSerializer):
    class Meta:
        model=Chat
        fields='__all__'

class ChatInstanceSerializer(serializers.ModelSerializer):
    class Meta:
        model=ChatInstance
        fields='__all__'
        


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model=Message
        fields='__all__'

class UserInterestSerializer(serializers.ModelSerializer):
    class Meta:
        model=UserInterest
        fields='__all__'


class DiscoverySerializer(serializers.ModelSerializer):
    class Meta:
        model=Discovery
        fields='__all__'

    