from django.db import models
from apps.authentication.models import User

class AIChat(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
    prompt=models.CharField(max_length=9999999,null=True,blank=True)
    answer=models.CharField(max_length=99999999,null=True,blank=True)
    raw_response=models.JSONField(null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return self.prompt


class AllAiChats(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
    chats=models.ManyToManyField(AIChat)
    id=models.CharField(max_length=5000,editable=False,primary_key=True)
    created_at=models.DateTimeField(auto_now_add=True)