"""
scheduler.py - Runs cron-based automation tasks (e.g. "turn on porch light at 7pm").
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import models
import mqtt_client

_scheduler = BackgroundScheduler()


def _run_schedule(schedule_id, device_id, action):
    device = models.get_device(device_id)
    if not device:
        return
    payload = action.split(":", 1)[1] if ":" in action else action
    mqtt_client.publish(device["mqtt_topic"], payload)
    models.log_event(device_id, f"automation ran -> {action}", source="schedule")
    models.mark_schedule_run(schedule_id)


def _register_job(schedule):
    minute, hour, day, month, day_of_week = schedule["cron_expr"].split()
    trigger = CronTrigger(
        minute=minute, hour=hour, day=day, month=month, day_of_week=day_of_week
    )
    _scheduler.add_job(
        _run_schedule,
        trigger=trigger,
        args=[schedule["id"], schedule["device_id"], schedule["action"]],
        id=f"schedule-{schedule['id']}",
        replace_existing=True,
    )


def reload_jobs():
    """Sync APScheduler jobs with what's currently enabled in the database."""
    for job in _scheduler.get_jobs():
        job.remove()
    for schedule in models.list_schedules():
        if schedule["enabled"]:
            _register_job(schedule)


def start():
    reload_jobs()
    _scheduler.start()
