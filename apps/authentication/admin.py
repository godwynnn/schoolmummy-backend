from django.contrib import admin
from .models import Profile, User, DeletedUser
admin.site.register([User,Profile, DeletedUser])