from django.contrib import admin

# Register your models here.
from .models import User,ConfirmationCodes

admin.site.register(User)
admin.site.register(ConfirmationCodes)