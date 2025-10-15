from django.contrib import admin

from apps.academy.models import (Campus, Session,Term,
                                 Subject,SchoolClass,Section,Attendance,School,Topics,Organization,TestType,
                                 AcademicCycle
                                 
                                 )

admin.site.register([Campus,Session,Term,
                     Subject,SchoolClass,Section,Attendance,School,Topics,Organization,TestType,AcademicCycle])
