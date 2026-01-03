from django.contrib import admin
from .models import *
# Register your models here.

admin.site.register([Applications,Student,StudentCourses,Score,Report,ReportPin, StudentSchoolProfile])
