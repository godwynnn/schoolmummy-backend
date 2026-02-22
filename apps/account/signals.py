from django.contrib.auth import get_user_model
from django.dispatch import receiver
from django.db.models.signals import post_save
from .models import User
from django.contrib.auth.hashers import make_password
from django.template.loader import render_to_string
from django.conf import settings
from apps.pay.models import Wallets



@receiver(post_save,sender=User)
def CreateProfiles(sender, instance, created, **kwargs):
    if created:
        Wallets.objects.create(user=instance)
        
