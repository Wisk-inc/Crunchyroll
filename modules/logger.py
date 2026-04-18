import logging
import os
from pathlib import Path

# Base directory for the project
BASE_DIR = Path.home() / "crunchyroll-dl"
LOG_DIR = BASE_DIR / "logs"

# Ensure log directory exists
os.makedirs(LOG_DIR, exist_ok=True)

ERROR_LOG = LOG_DIR / "errors.log"
DOWNLOAD_LOG = LOG_DIR / "download.log"

# Configure logging
error_logger = logging.getLogger("error_logger")
error_logger.setLevel(logging.ERROR)
error_handler = logging.FileHandler(ERROR_LOG)
error_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
error_logger.addHandler(error_handler)

activity_logger = logging.getLogger("activity_logger")
activity_logger.setLevel(logging.INFO)
activity_handler = logging.FileHandler(DOWNLOAD_LOG)
activity_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
activity_logger.addHandler(activity_handler)

def log_error(message):
    error_logger.error(message)

def log_activity(message):
    activity_logger.info(message)
