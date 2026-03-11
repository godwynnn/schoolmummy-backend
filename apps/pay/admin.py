from django.contrib import admin

from apps.base.models import AccountDetail
from .models import *

admin.site.register(Payment)
admin.site.register(Transfers)
admin.site.register(Banks)
admin.site.register(Wallets)
admin.site.register(PartnerCommisions)
admin.site.register(Invoice)
admin.site.register(InvoiceItem)
admin.site.register(AccountDetail)
admin.site.register(Transaction)
