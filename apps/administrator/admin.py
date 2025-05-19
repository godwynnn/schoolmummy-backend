from django.contrib import admin

from apps.administrator.models import AdminPlan, Administrator, ChosenPlan

# Register your models here.
admin.site.register([Administrator,ChosenPlan])