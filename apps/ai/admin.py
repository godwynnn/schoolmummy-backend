from django.contrib import admin
from .models import *

admin.site.register([ChatInstance,Chat,Message, Discovery, UserInterest])
