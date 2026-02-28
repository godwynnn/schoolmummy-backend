from django.contrib import admin

from .models import JoinRequest, TeacherSchoolProfile, TeacherCampusProfile,Contract, TeacherClassProfile,TeacherInvoice

# Register your models here.


admin.site.register([JoinRequest, TeacherSchoolProfile,Contract, TeacherCampusProfile, TeacherClassProfile,TeacherInvoice,])
