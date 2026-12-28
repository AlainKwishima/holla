"""Optional external service settings.

Copy this file to localsettings.py and fill in the credentials needed for
the integrations you use. localsettings.py is ignored by Git.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Local development defaults. These override the legacy values in settings.py
# only when this file is copied to localsettings.py.
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'local-development-only-change-this-before-deploying',
)
DEBUG = os.environ.get('DJANGO_DEBUG', 'true').lower() in {'1', 'true', 'yes', 'on'}
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]').split(',')
    if host.strip()
]
CSRF_TRUSTED_ORIGINS = ['http://localhost', 'http://127.0.0.1']
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_ROOT = BASE_DIR / 'media'
TIME_ZONE = os.environ.get('TIME_ZONE', 'Africa/Nairobi')
CHANNEL_LAYERS = {
    'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'},
}

# Set DB_NAME to use PostgreSQL instead of the default local SQLite database.
if os.environ.get('DB_NAME'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ['DB_NAME'],
            'USER': os.environ.get('DB_USERNAME', ''),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
            'PORT': os.environ.get('DB_PORT', '5432'),
        },
    }

AMI_HOST = os.environ.get('AMI_HOST', '127.0.0.1')
AMI_PORT = int(os.environ.get('AMI_PORT', '5038'))
AMI_USER = os.environ.get('AMI_USER', '')
AMI_SECRET = os.environ.get('AMI_SECRET', '')

TICKET_URL = os.environ.get('TICKET_URL', '')
TICKET_USERNAME = os.environ.get('TICKET_USERNAME', '')
TICKET_PASS = os.environ.get('TICKET_PASS', '')
SEND_TICKET_NOTIFICATIONS = os.environ.get(
    'SEND_TICKET_NOTIFICATIONS', 'false'
).strip().lower() in {'1', 'true', 'yes', 'on'}

EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_BACKEND = (
    'django.core.mail.backends.console.EmailBackend'
    if DEBUG and not EMAIL_HOST
    else 'django_imap_backend.ImapBackend'
)
EMAIL_IMAP = os.environ.get('EMAIL_IMAP', EMAIL_HOST)
EMAIL_IMAP_PORT = int(os.environ.get('EMAIL_IMAP_PORT', '993'))
EMAIL_SMTP_PORT = int(os.environ.get('EMAIL_SMTP_PORT', '587'))
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', EMAIL_HOST_USER)
SUPPORT_EMAIL = os.environ.get('SUPPORT_EMAIL', EMAIL_HOST_USER)

API_URL = os.environ.get('API_URL', '')
API_USR = os.environ.get('API_USR', '')
API_PASS = os.environ.get('API_PASS', '')

FB_TOKEN = os.environ.get('FB_TOKEN', '')
FB_PAGE_ID = os.environ.get('FB_PAGE_ID', '')
FB_VERIFY_TOKEN = os.environ.get('FB_VERIFY_TOKEN', '')

TW_API_KEY = os.environ.get('TW_API_KEY', '')
TW_API_SECRET = os.environ.get('TW_API_SECRET', '')
TW_TOKEN = os.environ.get('TW_TOKEN', '')
TW_ACCESS_TOKEN = os.environ.get('TW_ACCESS_TOKEN', '')
TW_ACCESS_TOKEN_SECRET = os.environ.get('TW_ACCESS_TOKEN_SECRET', '')
