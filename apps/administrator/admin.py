from django.contrib import admin

from apps.administrator.models import Administrator, TeacherInvite

# Register your models here.
admin.site.register([Administrator, TeacherInvite])