from django.contrib import admin

# Register your models here.
from .models import Plan, ProfessionalProfile
admin.site.register((Plan, ProfessionalProfile))