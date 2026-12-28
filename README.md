# Holla

Holla is a Django call center application with optional Asterisk, Redis/Celery, and ticket/email integrations.

## Local development setup

Requirements: Python 3.13, Node.js, Yarn 1, and Pango/GLib for PDF rendering. `requirements.txt` and `yarn.lock` pin the project dependencies. On macOS with Homebrew:

```sh
brew install pango
export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib"
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
yarn install --frozen-lockfile
cp holla/localsettings.example.py holla/localsettings.py
.venv/bin/python manage.py migrate
TICKETTHREAD=1 .venv/bin/python manage.py createsuperuser
TICKETTHREAD=1 .venv/bin/python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The local defaults use SQLite, an in-memory Channels layer, and development-only Django settings. No database or Redis service is needed for the basic web app.

`TICKETTHREAD=1` prevents the legacy ticket polling thread from contacting external services during local startup. Do not set it when intentionally running that integration with its credentials configured.

## Checks

```sh
TICKETTHREAD=1 .venv/bin/python manage.py check
TICKETTHREAD=1 .venv/bin/python manage.py test
```

## Optional integrations

Celery tasks need Redis at `localhost:6379` by default. Start a worker with:

```sh
TICKETTHREAD=1 .venv/bin/celery -A holla worker -l info
```

Phone operations require a configured Asterisk AMI server. Ticket polling and email processing require the corresponding remote service settings. Provide their credentials through environment variables before enabling integrations. Keep credentials outside Git.

Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS` through the environment when deploying. The built-in secret and host defaults are for local development only.
