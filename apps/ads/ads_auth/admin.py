from django.contrib import admin

# Register your models here.
from .models import ConfirmationCodes,AdsProfile

admin.site.register((ConfirmationCodes,AdsProfile))