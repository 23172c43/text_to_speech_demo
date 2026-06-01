import os
import time
import threading
import logging

from app.config import UPLOAD_DIR, UPLOAD_TTL_HOURS, CLEANUP_INTERVAL_MINUTES

logger = logging.getLogger(__name__)


def cleanup_uploads_once():
    if not os.path.isdir(UPLOAD_DIR):
        return

    now = time.time()
    ttl_seconds = UPLOAD_TTL_HOURS * 3600

    for name in os.listdir(UPLOAD_DIR):
        path = os.path.join(UPLOAD_DIR, name)
        if not os.path.isfile(path):
            continue
        age = now - os.path.getmtime(path)
        if age > ttl_seconds:
            try:
                os.remove(path)
                logger.info("Removed old upload file: %s", path)
            except Exception:
                logger.exception("Failed removing upload file: %s", path)


def start_cleanup_daemon():
    def loop():
        while True:
            cleanup_uploads_once()
            time.sleep(CLEANUP_INTERVAL_MINUTES * 60)

    t = threading.Thread(target=loop, daemon=True)
    t.start()
