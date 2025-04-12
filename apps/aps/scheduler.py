from apscheduler.schedulers.background import BackgroundScheduler
from .scheduled_tasks import CreateSession, SetCurrentSession,UpdateTerms,CreateTerm



def start():
    scheduler = BackgroundScheduler()
    scheduler.add_job(CreateSession, 'interval', minutes=1)
    scheduler.add_job(SetCurrentSession, 'interval', minutes=1)
    scheduler.add_job(CreateTerm, 'interval', minutes=1)
    scheduler.add_job(UpdateTerms, 'interval', minutes=1)

    scheduler.start()
