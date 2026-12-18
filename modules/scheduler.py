"""Optional local background job discovery. Disabled until user opts in."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from database.db import get_connection

logger=logging.getLogger("jobpilot.scheduler")
_scheduler=None

def _setting(key, default):
    with get_connection() as c:
        row=c.execute("SELECT setting_value FROM app_settings WHERE setting_key=?",(key,)).fetchone()
    return row[0] if row else default

def discover_from_profile():
    try:
        from modules.profile_manager import load_profile
        from modules.job_sources import fetch_all_sources
        from modules.job_search import save_discovered_jobs
        profile=load_profile(); roles=profile.get("preferred_roles") or []
        if not roles: return
        jobs,errors=fetch_all_sources(roles[:8],limit_per_keyword=25,include_remotive=True,include_jobicy=True)
        inserted,updated=save_discovered_jobs(jobs)
        with get_connection() as c:
            c.execute("INSERT INTO activity_log(event,details) VALUES(?,?)",("Scheduled job discovery",f"{len(jobs)} received, {inserted} new, {updated} refreshed"))
            if errors: c.execute("INSERT INTO activity_log(event,details) VALUES(?,?)",("Job source warning","; ".join(errors)[:1500]))
    except Exception:
        logger.exception("Scheduled discovery failed")

def start_scheduler():
    global _scheduler
    if _scheduler is not None: return _scheduler
    if _setting("auto_discovery_enabled","0") != "1": return None
    try: hours=max(1,min(168,int(_setting("auto_discovery_hours","24"))))
    except ValueError: hours=24
    _scheduler=BackgroundScheduler(daemon=True)
    _scheduler.add_job(discover_from_profile,"interval",hours=hours,id="jobpilot_discovery",replace_existing=True,max_instances=1)
    _scheduler.start()
    return _scheduler

def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running: _scheduler.shutdown(wait=False)
    _scheduler=None
