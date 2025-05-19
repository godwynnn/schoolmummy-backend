from apscheduler.schedulers.background import BackgroundScheduler
from .scheduled_tasks import CreateAdminMonthlySubscriptions, CreateSession, SetCurrentSession, UpdateAdminPremiumStatus,UpdateTerms,CreateTerm



def start():
    scheduler = BackgroundScheduler()
    scheduler.add_job(CreateSession, 'interval', minutes=1)
    scheduler.add_job(SetCurrentSession, 'interval', minutes=1)
    scheduler.add_job(CreateTerm, 'interval', minutes=1)
    scheduler.add_job(UpdateTerms, 'interval', minutes=1)
    scheduler.add_job(CreateAdminMonthlySubscriptions, 'interval', minutes=0.2)
    scheduler.add_job(UpdateAdminPremiumStatus, 'interval', minutes=0.2)

    scheduler.start()
