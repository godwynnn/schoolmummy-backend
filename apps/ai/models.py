from django.db import models
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id
from django.utils import timezone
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
    id=models.CharField(max_length=255,editable=False,primary_key=True)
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
        on_delete=models.CASCADE,
        related_name='children'
    )  # Links AI response to a specific user prompt

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.role} @ {self.timestamp}"




class AITokenUsageBase(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)

    class Meta:
        abstract = True


class DailyTokenUsage(AITokenUsageBase):
    date = models.DateField(default=timezone.now)

    class Meta:
        unique_together = ("user", "date")
        indexes = [
            models.Index(fields=["user", "date"]),
        ]


class MonthlyTokenUsage(AITokenUsageBase):
    year = models.PositiveIntegerField()
    month = models.PositiveIntegerField()

    class Meta:
        unique_together = ("user", "year", "month")
        indexes = [
            models.Index(fields=["user", "year", "month"]),
        ]


class AIUsageLog(models.Model):
    """
    Optional but HIGHLY recommended for audit, analytics, and disputes
    """
    PROVIDER_CHOICES = (
        ("gemini", "Gemini"),
        ("hf", "HuggingFace"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES)
    model = models.CharField(max_length=100)

    prompt_tokens = models.PositiveIntegerField()
    completion_tokens = models.PositiveIntegerField()
    total_tokens = models.PositiveIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    metadata = models.JSONField(blank=True, null=True)





class UserInterest(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="interests"
    )
    interests = models.JSONField(default=list)  # list of interest keys
    is_skipped = models.BooleanField(default = False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)



class Discovery(models.Model):
    date = models.DateField(db_index=True)
    id = models.CharField(primary_key=True, max_length=50, default=generate_custom_id, editable=False)
    title = models.CharField(max_length=255)
    intro = models.TextField(default='')
    content = models.TextField(default='')

    interest_key = models.CharField(max_length=100, db_index=True)

    image_url = models.URLField(blank=True, null=True)
    source_url = models.URLField(blank=True, null=True)

    # Used for 14-day rotation control
    topic_hash = models.CharField(
        default='',
        max_length=64,
        db_index=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["interest_key", "topic_hash"]),
            models.Index(fields=["date", "interest_key"]),
        ]
        ordering = ["-date", "created_at"]
