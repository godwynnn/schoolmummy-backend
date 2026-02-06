from django.contrib import admin

from .models import JoinRequest, TeacherSchoolProfile, TeacherCampusProfile, TeacherClassProfile,TeacherInvoice

# Register your models here.


admin.site.register([JoinRequest, TeacherSchoolProfile, TeacherCampusProfile, TeacherClassProfile,TeacherInvoice])
