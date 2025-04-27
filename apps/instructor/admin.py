from django.contrib import admin

from .models import Teacher, JoinRequest

# Register your models here.


admin.site.register([Teacher,JoinRequest])
