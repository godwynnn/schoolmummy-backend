from django.contrib import admin

from apps.academy.models import (Campus, Session,
                                 Subject,SchoolClass,Section,School,Topics,Organization,TestType,
                                 AcademicCycle, StudentClassProfile
                                 
                                 )

admin.site.register([Campus,Session,
                     Subject,SchoolClass,Section,School,Topics,Organization,TestType,AcademicCycle, StudentClassProfile])
