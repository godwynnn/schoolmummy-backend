from django.contrib import admin
from .models import *
# Register your models here.

admin.site.register(Question)
admin.site.register(Test)
admin.site.register(Submission)
admin.site.register(MockTest)
admin.site.register(Revision)