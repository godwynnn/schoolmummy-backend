from django.contrib import admin

from apps.academy.models import (Campus, Session,
                                 Subject,SchoolClass,Section,Attendance,School,Topics,Organization,TestType,
                                 AcademicCycle
                                 
                                 )

admin.site.register([Campus,Session,
                     Subject,SchoolClass,Section,Attendance,School,Topics,Organization,TestType,AcademicCycle])
