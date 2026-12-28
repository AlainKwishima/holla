import os

from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'holla.settings')

celery_app = Celery(
    'holla',
    broker=os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
    backend=os.environ.get('CELERY_RESULT_BACKEND', 'rpc://'),
)

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
celery_app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
celery_app.autodiscover_tasks()

celery_app.conf.update(
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    timezone='UTC',
    enable_utc=True,
)

# celery_app.conf.beat_schedule = {
#     'run-my-task-every-second': {
#         'task': 'tasks.execute_call',
#         'schedule': 1.0,  # Run every 10 seconds
#     },
# }
celery_app.conf.beat_schedule = {
    'run-my-task-every-second': {
        'task': 'holla.tasks.execute_queues',
        'schedule': 3.0,  # Run every 10 seconds
    },
}

@celery_app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
