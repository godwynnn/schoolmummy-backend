from filelock import FileLock, Timeout
import logging
import sys
from django.apps import AppConfig

logger = logging.getLogger(__name__)


class ApsConfig(AppConfig):
    name = "apps.aps"

    def ready(self):
        # Avoid running during management commands
        if any(cmd in sys.argv for cmd in ["migrate", "makemigrations", "collectstatic", "shell"]):
            return

        lock = FileLock("apscheduler.lock", timeout=0)

        try:
            lock.acquire()
        except Timeout:
            logger.info("APScheduler already running in another process.")
            return

        from .scheduler import start_scheduler
        logger.info("Starting APScheduler (filelock)")
        # start_scheduler()
