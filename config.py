from pathlib import Path
APP_NAME = "JobPilot"
APP_VERSION = "1.0.0"
BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "jobs.db"
RESUME_DIR = BASE_DIR / "resume"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"
ASSETS_DIR = BASE_DIR / "assets"
for directory in (DATABASE_DIR, RESUME_DIR, REPORTS_DIR, LOGS_DIR, ASSETS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
