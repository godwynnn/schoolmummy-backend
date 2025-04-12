from django.contrib import admin
from .models import (HostingInvoice,Website,RequestAnalytics)



admin.site.register([Website,HostingInvoice,RequestAnalytics])