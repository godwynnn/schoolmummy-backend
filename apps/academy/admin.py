from django.contrib import admin

from apps.academy.models import (Campus, Courses,Categories,Sessions,DaysPerWeek,Modules,Topics,Assignments,Term,
                                 Subject,Class,Section,Attendance,School)

admin.site.register([Campus, Courses,Categories,Sessions,DaysPerWeek,Modules,Topics,Assignments,Term,
                     Subject,Class,Section,Attendance,School])
