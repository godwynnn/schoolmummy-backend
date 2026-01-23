from django.contrib import admin
from .models import Profile, User, DeletedUser,Address
admin.site.register([User,Profile, DeletedUser,Address])