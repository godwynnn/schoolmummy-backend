from django.contrib import admin

from apps.administrator.models import AdminPlan, Administrator

# Register your models here.
admin.site.register([Administrator,AdminPlan])