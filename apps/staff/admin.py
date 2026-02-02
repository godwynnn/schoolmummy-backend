from django.contrib import admin

from apps.staff.models import Role, Staff

# Register your models here.

admin.site.register([Staff, Role])