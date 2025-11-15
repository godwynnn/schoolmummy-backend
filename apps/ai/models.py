from django.db import models
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id

# class AIChat(models.Model):
#     user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
#     prompt=models.CharField(max_length=9999999,null=True,blank=True)
#     answer=models.CharField(max_length=99999999,null=True,blank=True)
#     raw_response=models.JSONField(null=True,blank=True)
#     created_at=models.DateTimeField(auto_now_add=True)


#     def __str__(self):
#         return self.prompt


# class AllAiChats(models.Model):
#     user=models.ForeignKey(User,on_delete=models.CASCADE,null=True,blank=True)
#     chats=models.ManyToManyField(AIChat)
#     id=models.CharField(max_length=5000,editable=False,primary_key=True)
#     created_at=models.DateTimeField(auto_now_add=True)





# ------------------------------
# CHAT SYSTEM
# ------------------------------
class Chat(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chats',null=True,blank=True)
    id=models.CharField(max_length=5000,editable=False,primary_key=True)
    title = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # metadata
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Conversation {self.id}"


# ------------------------------
# For analytics / audit trail
# ------------------------------
class ChatInstance(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name="chat_instance",null=True,blank=True)
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    event_type = models.CharField(max_length=100)     # model_switch, rating, feedback, etc.
    data = models.JSONField(null=True,blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Event {self.id}"




# ------------------------------
# MESSAGES (User or AI)
# ------------------------------
class Message(models.Model):

    ROLE_CHOICES = [
        ('user', 'user'),
        ('ai', 'ai'),
    ]

    chat_instance = models.ForeignKey(ChatInstance, on_delete=models.CASCADE, related_name='messages',null=True,blank=True)
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()

    # ordering
    timestamp = models.DateTimeField(auto_now_add=True)

    # metadata
    token_count = models.IntegerField(null=True, blank=True)
    is_prompt = models.BooleanField(default=False)       # True if user prompt that triggered response
    parent_message = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='children'
    )  # Links AI response to a specific user prompt

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.role} @ {self.timestamp}"


