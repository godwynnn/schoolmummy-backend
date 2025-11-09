from rest_framework import serializers

from apps.authentication.serializers import UserSerializer
from .models import *


class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Status
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        comments =Comment.objects.filter(status=instance)
        replies_count = 0
        for comment in comments:
            replies_count += Reply.objects.filter(comment=comment).count()
        representation['comments_count'] = comments.count() + replies_count
        representation['comments'] =CommentSerializer(comments, many = True).data
        return representation


class SpaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Space
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['statuses'] = StatusSerializer(instance.statuses,many=True).data
        return representation
    

class ReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = Reply
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data

        return representation
    

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['replies'] = ReplySerializer(Reply.objects.filter(comment=instance),many=True).data
        representation['user'] = UserSerializer(instance.user,many=False).data

        return representation



