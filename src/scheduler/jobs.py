from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from src.utils.config_loader import get_settings


def start_scheduler() -> None:
    from src.main import run_daily

    settings = get_settings().get("scheduler", {})
    scheduler = BlockingScheduler(timezone=settings.get("timezone", "Asia/Shanghai"))
    for name, job in settings.get("jobs", {}).items():
        scheduler.add_job(run_daily, CronTrigger.from_crontab(job["cron"]), id=name, kwargs={"date_str": None})
    scheduler.start()
