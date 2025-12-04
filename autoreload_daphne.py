import subprocess
import time
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

DAPHNE_CMD = [
    "daphne",
    "-e", "ssl:8000:privateKey=127.0.0.1+1-key.pem:certKey=127.0.0.1+1.pem",
    "sms.asgi:application"
]

IGNORE_FOLDERS = {"venv", "__pycache__", ".git", "node_modules",'media','templates'}
IGNORE_FILES = {"db.sqlite3", "db.sqlite3-journal","127.0.0.1+1.pem", '127.0.0.1+1-key.pem'}

class ReloadHandler(FileSystemEventHandler):
    def on_any_event(self, event):
        # Skip ignored folders
        if any(part in IGNORE_FOLDERS for part in event.src_path.split(os.sep)):
            return
        # Skip ignored files
        if os.path.basename(event.src_path) in IGNORE_FILES:
            return

        global proc
        print(f"🔄 Detected changes in {event.src_path} — restarting Daphne...")
        try:
            proc.terminate()
        except Exception:
            pass
        start_daphne()


def start_daphne():
    global proc
    print("🚀 Starting Daphne...")
    proc = subprocess.Popen(DAPHNE_CMD)


if __name__ == "__main__":
    start_daphne()

    event_handler = ReloadHandler()
    observer = Observer()
    observer.schedule(event_handler, ".", recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
