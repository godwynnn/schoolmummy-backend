from apscheduler.schedulers.background import BackgroundScheduler
from .scheduled_tasks import ActivateHostingInvoice, CreateEmailInvoice, ConfirmPayment, ActivateWebsite, CreateHostingInvoice, DeactivateWebsite,DeactivateHostingInvoice,NotifyClientHostingExpiry,NotifyClientUnpaidHostingInvoice, SendScheduledEmail



def start():
    scheduler = BackgroundScheduler()
    scheduler.add_job(ActivateHostingInvoice, 'interval', minutes=5)
    scheduler.add_job(DeactivateHostingInvoice, 'interval', minutes=310)
    scheduler.add_job(SendScheduledEmail, 'interval', minutes=10)
    scheduler.add_job(DeactivateWebsite, 'interval', minutes=310)
    scheduler.add_job(NotifyClientHostingExpiry, 'interval', minutes=310)
    scheduler.add_job(NotifyClientUnpaidHostingInvoice, 'interval', minutes=310)
    scheduler.add_job(CreateHostingInvoice, 'interval', minutes=310)
    scheduler.add_job(ActivateWebsite, 'interval', minutes=5)
    scheduler.add_job(ConfirmPayment, 'interval', minutes=310)
    scheduler.add_job(CreateEmailInvoice, 'interval', minutes=310)

    scheduler.start()
