from django.contrib import admin

from .models import Teacher, JoinRequest, TeacherSchoolProfile, TeacherCampusProfile, TeacherClassProfile

# Register your models here.


admin.site.register([Teacher,JoinRequest, TeacherSchoolProfile, TeacherCampusProfile, TeacherClassProfile])
