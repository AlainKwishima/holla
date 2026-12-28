# Holla Backend Reliability Audit

Status: code and local database validation complete for the repaired findings below. Staging integrations and deployment security values remain unverified because no staging credentials, safe test targets, or proxy/domain settings are available in the repository.

## Audit scope and evidence

- Reviewed the URL configuration (175 current URL patterns including static/media and DRF variants), backend view/API/serializer/model/task/websocket code, migrations, role fixtures, and the Technical and User Manuals.
- The Technical Manual describes Django, PostgreSQL, Nginx/Gunicorn, and Asterisk 18. No API specification, Postman collection, or external client implementation exists in this repository. Asterisk HTTP calls in `main/conf/extensions.conf` and `main/conf/extsample.conf` remain the in-repository compatibility reference.
- Latest complete test run: **52 tests passed on SQLite** and **52 tests passed on a temporary PostgreSQL 17 instance**. The PostgreSQL instance was isolated and removed after the run.
- `manage.py check` passes. `makemigrations --check --dry-run` reports no model drift. `git diff --check` is included in the final check pass.
- `manage.py check --deploy` has no code-level async error. It reports five deployment configuration warnings: HSTS, HTTPS redirect, secure session cookie, secure CSRF cookie, and `DEBUG=True`. These need the real domain and TLS termination/proxy configuration.
- No staging Asterisk/AMI, SMTP, SMS, or remote ticket services were contacted. During the local route sweep, existing email/feed paths logged connection-refused or missing-feed messages; those integrations are not configured here.
- The earlier exploratory GET sweep counted 27 errors among 91 non-parameter paths; this was not a valid-input route test. Parameterized routes and every page still need a route-by-route matrix before claiming all 175 current patterns have full runtime coverage.
- A disposable-database authenticated GET sweep substituted placeholder values into **147 paths** from the 150 simple route entries expressible through Django's route pattern API. Results: 122×200, 12×405, 11×404, 2×302, and **zero 5xx**. This is a smoke pass with empty/placeholder records, not proof of every valid business workflow or all 175 regex/DRF variants.

## Findings and current disposition

| ID | Severity | Finding | Current disposition and evidence |
|---|---|---|---|
| A-01 | Critical | Anonymous `GET /endpoints/` attempted telephony provisioning. | **Fixed with approval.** GET is 405; admin-only CSRF-protected POST is atomic and idempotent. Five provisioning tests pass. Existing local rows 1026–1098 were left untouched because no pre-audit backup establishes their origin. |
| A-02 | High | Call recording copy used a shell command built from CDR values. | **Fixed.** Validated `Path` containment plus Python copy; normal and traversal rejection tests pass. |
| A-03 | High | AOR/auth/endpoint APIs exposed telephony configuration anonymously. | **Code fixed; deployment gated.** Token/session authentication is required and covered by tests. This can affect an external client; confirm the legacy Asterisk/configuration client against staging before production rollout. |
| A-04 | High | Location and source inbox queries used PostgreSQL-only `distinct(field)`. | **Fixed.** Portable ORM grouping and deterministic latest-message selection; location, SMS, and WhatsApp tests pass. |
| A-05 | High | Date filters mixed aware bounds with `USE_TZ=False`. | **Fixed for audited call/case/API/report paths.** Shared Africa/Nairobi local naive range helpers and date-boundary tests are in place. Global timezone convention was not changed. |
| A-06 | High | Wallboard and report calculations depended on PostgreSQL-only casts/JSON/string SQL. | **Fixed for live audited routes.** Report metrics and IVR language parsing use ORM/Python; wallboard data uses portable queries. Report and wallboard request tests pass on both databases. Legacy SQL expressions remain only in comments or unreachable compatibility code. |
| A-07 | Medium | Role detail/edit routes and controls were broken. | **Fixed within current permission model.** List, detail, create, and edit work; create/edit are admin-only. No role deletion was added because no safe deletion policy exists in the code. |
| A-08 | High | Case detail route and AOR serializer field name were mismatched. | **Fixed.** Detail route resolves to an authenticated retrieve view; `maxcontacts` preserves the legacy response name. API tests pass. |
| A-09 | High | SMS websocket had no authenticated per-user room boundary. | **Locally fixed.** Auth middleware, unauthenticated close, per-user group isolation, and malformed payload tests pass. No in-repo producer or active browser caller was found, so live SMS delivery remains unverified. |
| A-10 | High | Ticket PDF export used an invalid list view implementation. | **Fixed.** Authenticated single-ticket PDF response and missing-ticket 404 are tested. External ticket-service behavior remains separate. |
| A-11 | Medium | Missing call audio and unconfigured queue endpoints could produce server errors. | **Fixed for confirmed paths.** Missing CDR/audio returns 404; invalid queue status returns 400; absent endpoint/queue returns 409. Queue, transfer, and conference mutations require POST. Tests cover missing records, bad status, and unsupported GET. |
| A-12 | Medium | Dynamic form relationship IDs did not persist. | **Fixed.** Submitted IDs are parsed and validated; empty/invalid/valid relations are covered. |
| A-13 | Medium | Unsupported methods on source contacts and calendar events caused server errors. | **Fixed.** Explicit method responses and valid POST behavior are tested. |
| A-14 | Medium | Missing form, survey, and comment records returned inconsistent errors. | **Fixed for confirmed routes.** Form uses rendered 404; survey and comment JSON routes return 404; tests cover these responses. More parameterized routes still require inventory-based runtime coverage. |
| A-15 | Blocked | External Asterisk, SMTP, SMS, and ticket delivery cannot be proven locally. | **Blocked on staging.** Required inputs: staging host/credentials and safe test phone/recipient/ticket target, plus client docs if available. Local mocks do not prove delivery or protocol compatibility. |
| A-16 | Medium | SMS route rendered the wrong template. | **Fixed.** SMS uses the SMS template and tests pass. |
| A-17 | High | OTP code exists but login policy and delivery are not settled. | **Deferred by user decision.** OTP remains optional/unwired; no delivery path or sign-in requirement was enabled. |
| A-18 | High | A process-wide async safety override caused Django deploy check failure. | **Fixed.** Override removed and ORM-backed wall data path made synchronous. Deploy check now has only environment-dependent security warnings. |
| A-19 | High | Fresh user setup lacked canonical roles and custom manager dropped extra fields. | **Fixed.** Migration seeds the four documented IDs/names, duplicate role fixture row removed, and manager/superuser tests pass. |
| A-20 | Medium | First-login log interval helper indexed a missing row. | **Fixed.** Guarded and user-scoped; test passes. |
| A-21 | Medium | Shared modal controls have hard-coded colors in dark mode. | **Not part of this backend repair.** Needs visual review in the UI workstream. |
| A-22 | High | Calendar event form submitted a date range directly to time fields. | **Fixed.** Valid create and malformed input tests pass. |
| A-23 | Medium | Optional dynamic form fields could be stored as null in non-null text columns. | **Fixed.** Missing optional values normalize to empty strings; test passes. |
| A-24 | Medium | Custom 404 handler passed an exception in the wrong context shape. | **Fixed.** Missing form route returns a rendered 404; test passes. |

## Migration and setup notes

- New initial migrations were added for previously unmigrated local apps, followed by data/default migrations. Existing installs that created these app tables outside migrations must use Django's documented fake-initial adoption procedure after verifying schema equivalence; do not blindly apply initial migrations to a populated database.
- Generated-at-import model defaults for person/case/ticket numbers, mail timestamps, and endpoint `strat` values are now callable defaults, so new records no longer inherit one frozen value from process start or migration generation.
- SQLite and PostgreSQL test database creation and the full discovered suite pass. PostgreSQL validation used a fresh isolated local PostgreSQL 17 server.

## Remaining verification before production

1. Reconcile all 175 URL patterns into a route matrix and exercise each user-facing route with valid IDs/payloads, invalid IDs, and method/auth checks. The 52-test suite plus 147-path smoke pass covers repaired findings but is not complete per-pattern coverage.
2. Confirm AOR/auth/endpoint authentication and response contracts against the documented external clients or staging Asterisk configuration.
3. Run safe staging integration checks for AMI call control, SMTP, SMS/websocket delivery, and the ticket API.
4. Configure deployment `DEBUG=False`, allowed hosts, TLS proxy behavior, HSTS, and secure cookies using the actual deployment domain and ingress. The current development config intentionally cannot establish these values.
5. Review migration adoption against the production schema and take an operator-managed backup before applying to a populated deployment.

These are concrete deployment/runtime dependencies; no code-only test can prove them without the corresponding environment and client information.
