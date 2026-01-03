from django.contrib import admin
from .models import Email, ScheduledEmail,ApprovalCode
# Register your models here.


admin.site.register([Email,ScheduledEmail])