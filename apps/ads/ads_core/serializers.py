from rest_framework import serializers
from django.contrib.auth.models import AnonymousUser, User
from rest_framework.authtoken.models import Token

from .models import *



# class SocialMediaWebsitesSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = SocialMediaWebsites
#         fields = '__all__'




class WebsiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Website
        fields = '__all__'
