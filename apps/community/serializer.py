from rest_framework import serializers

from apps.authentication.serializers import UserSerializer
from .models import *


class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Status
        fields = '__all__'


    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['user'] = UserSerializer(instance.user,many=False).data
        comments =Comment.objects.filter(status=instance)
        replies_count = 0
        for comment in comments:
            replies_count += Reply.objects.filter(comment=comment).count()
        data['comments_count'] = comments.count() + replies_count
        data['comments'] =CommentSerializer(comments, many = True).data
        return data


class SpaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Space
        fields = '__all__'
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['statuses'] = StatusSerializer(instance.statuses,many=True).data
        return data
    

class ReplySerializer(serializers.ModelSerializer):
    class Meta:
        model = Reply
        fields = '__all__'
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['user'] = UserSerializer(instance.user,many=False).data

        return data
    

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = '__all__'
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['replies'] = ReplySerializer(Reply.objects.filter(comment=instance),many=True).data
        data['user'] = UserSerializer(instance.user,many=False).data

        return data



