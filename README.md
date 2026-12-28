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

SQLite remains the default. For PostgreSQL, set `DATABASE_URL` before running Django commands; the pinned PostgreSQL driver is already in `requirements.txt`:

```sh
export DATABASE_URL='postgresql://USER:PASSWORD@HOST:5432/DB_NAME?sslmode=require'
TICKETTHREAD=1 .venv/bin/python manage.py migrate
TICKETTHREAD=1 .venv/bin/python manage.py check
```

Use the provider’s connection values and keep the URL in your deployment secret store. A local SQLite file can also be selected with `DATABASE_URL=sqlite:///db.sqlite3`; the default without `DATABASE_URL` is unchanged.

## Checks

```sh
TICKETTHREAD=1 .venv/bin/python manage.py check
TICKETTHREAD=1 .venv/bin/python manage.py test
```

## Frontend styles

The application keeps Django templates and plain JavaScript. Tailwind CSS provides an incremental utility layer, while Bootstrap remains in place for screens that still depend on its widgets and plugin behavior.

The shared semantic token sheet is maintained at `main/static/src/css/holla-design-system.css`. Tailwind scans templates in all eight Django apps plus first-party browser JavaScript; keep its `@source` paths current when templates or scripts move.

```sh
yarn css:build
yarn css:watch
```

The production bundle is written to `main/static/dist/css/tailwind.css` and is checked in so Django can serve it without running Node in production. Rebuild it after changing template utility classes.

## Optional integrations

Celery tasks need Redis at `localhost:6379` by default. Start a worker with:

```sh
TICKETTHREAD=1 .venv/bin/celery -A holla worker -l info
```

Phone operations require a configured Asterisk AMI server. Ticket polling and email processing require the corresponding remote service settings. Provide their credentials through environment variables before enabling integrations. Keep credentials outside Git.

Ticket notifications are disabled unless `SEND_TICKET_NOTIFICATIONS=1` is set. Enable this only when the outgoing email integration is configured.

Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and `DJANGO_ALLOWED_HOSTS` through the environment when deploying. With debug disabled, HTTPS redirects and secure session/CSRF cookies default on. Set `DJANGO_SECURE_HSTS_SECONDS` only after confirming the site is served exclusively over HTTPS; subdomains and preload have separate opt-in flags. If TLS terminates at a trusted reverse proxy, set `DJANGO_TRUST_X_FORWARDED_PROTO=true` only when that proxy overwrites the forwarded protocol header. The built-in secret and host defaults are for local development only.
