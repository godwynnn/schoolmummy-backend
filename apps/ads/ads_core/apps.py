from django.apps import AppConfig


class AdsCoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.ads.ads_core'

    # def ready(self):
    #     from . import scheduler
    #     scheduler.start()