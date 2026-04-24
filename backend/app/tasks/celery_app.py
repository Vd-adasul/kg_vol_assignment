from celery import Celery
from celery.schedules import crontab
from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "voldoner",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.matching_tasks",
        "app.tasks.leaderboard_tasks",
        "app.tasks.escalation_tasks",
        "app.tasks.autopay_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "weekly-leaderboard": {
            "task": "app.tasks.leaderboard_tasks.compute_leaderboard",
            "schedule": crontab(hour=0, minute=0, day_of_week=1),
        },
        "hourly-escalation": {
            "task": "app.tasks.escalation_tasks.run_escalation_check",
            "schedule": crontab(minute=0),
        },
        "daily-autopay": {
            "task": "app.tasks.autopay_tasks.process_autopay",
            "schedule": crontab(hour=6, minute=0),
        },
    },
)
