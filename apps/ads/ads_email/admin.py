from django.contrib import admin
from .models import Email, ScheduledEmail,EmailInvoice
# Register your models here.


admin.site.register([Email,ScheduledEmail,EmailInvoice])