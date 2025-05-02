from django.contrib import admin

from .models import Teacher, JoinRequest, TeacherSchoolProfile, TeacherCampusProfile

# Register your models here.


admin.site.register([Teacher,JoinRequest, TeacherSchoolProfile, TeacherCampusProfile])
