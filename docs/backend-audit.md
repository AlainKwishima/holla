# Backend Audit

Last updated: 2026-12-28

## Verified and corrected

- The local SQLite database was backed up to `/tmp/holla-pre-migration-backup.sqlite3`. All five pending migrations were first tested on a copy, then applied locally. `migrate --plan` is clear and `manage.py check --database default` passes.
- Settings now accept `DATABASE_URL` for SQLite and PostgreSQL. PostgreSQL uses the already pinned `psycopg2-binary` driver. URL parsing was checked for PostgreSQL, absolute SQLite paths, and project-relative SQLite paths without making a network connection.
- Reports now return HTTP 400 for malformed or reversed date ranges across case, call, pivot, IVR, survey, wait, session, and interval filters. Per-user activity filters by the requested user. Survey pages show an empty state when no survey is configured.
- The workforce event API now requires session or token authentication. Event creation records the authenticated user and accepts the calendar date/time fields used by the model. Regression tests cover anonymous access and authenticated creation.
- The call/case API date filters now return a DRF 400 validation response for malformed or reversed ranges.
- Outbound service requests now have bounded connect/read timeouts; the Helpline requests use normal TLS certificate verification. Mail credentials and message/token payloads are no longer printed to stdout.
- `/api/users/` and `/api/groups/` now require administrator access. Invalid call/case API date filters return HTTP 400 instead of server errors.
- Forms field create/edit now use the backend's parent-field name, enforce same-form parent/section relationships, show stored booleans correctly, and use POST for activation changes. The form preview and HTML QA endpoint render actual fields.
- User and workforce management changes, ticket workflows, and report behavior are covered by Django regression tests. The application has no model migration drift.
- PDF export works on this Mac when the documented Homebrew GLib/Pango library path is in the environment. The ticket PDF tests pass with that path set.

## Remaining issues by severity

### Critical: external API access and contract verification

- `/api/cases/reports/` is a `ListCreateAPIView` without explicit authentication or permissions. It can expose case data and accepts writes under the current DRF defaults. The user asked to preserve this behavior until staging client verification, so it remains an open security finding.
- `/api/cases/` and `/api/cases/<id>/` require authentication, but the report endpoint does not. No consumer contract was found in this repository.
- Asterisk routes under `/api/calls/` include unauthenticated `CallView` GET/POST and IVR GET/POST paths. The endpoint allocator now requires an authenticated POST, as previously approved. These remaining routes may be required by Asterisk and must be tested with its configured client before changing their methods or authentication.
- `USSDServiceView` is CSRF-exempt by design and validates configured username/password/IP values. No gateway credentials or staging gateway are available here to validate that deployment contract.
- Before changing these public contracts, obtain the telephony/case API owner documentation and run the calls against staging. Until then, do not expose this checkout as a public production API.

### High: integrations and deployment

- PostgreSQL URL configuration parses correctly, but no PostgreSQL service or credentials are available for migrations, query execution, or the full test suite against PostgreSQL.
- Ticket synchronization has no configured API base URL. Email delivery tests hit a refused local mail connection. These require real staging endpoints and credentials.
- `check --deploy` needs deployment-specific HSTS and proxy decisions. HTTPS redirect and secure session/CSRF cookie defaults are enabled when `DJANGO_DEBUG=false`; HSTS is opt-in because it can affect every subdomain and browser clients.
- The SQLite backup is stored under `/tmp`, so it is a recovery point for this local migration only, not a durable backup policy.

### Medium: report definitions and remaining product data gaps

- Catalog metrics now link to data-backed reports. Legacy daily, hourly, weekday, and CDR detail URLs remain valid and render the new report template. Browser checks covered dark and light themes at 390px and 1440px; no page-level horizontal overflow was found. Long tables scroll within their results region, and empty results render outside that table so the message stays visible on narrow screens.
- First-call resolution is explicitly shown as a proxy: completed cases with one linked CDR divided by completed cases with at least one linked CDR.
- The IVR rate uses CDRs with the IVR disposition as its numerator and labels that limitation in the report. Gateway-specific disconnect reasons are not stored in the Holla CDR model.

## Validation record

- Full Django suite: 106 tests passed with the Homebrew native-library path set for WeasyPrint.
- Focused reports suite: 12 tests passed. The 27 authenticated report routes all returned successfully in an empty-data route sweep, including the legacy case JSON route after its stale model fields were corrected.
- `manage.py check`, `makemigrations --check --dry-run`, and `git diff --check` pass. Tailwind CSS builds successfully.
- All 114 Django templates compiled successfully after the report-template update.
- The metric report’s empty state was visually checked at mobile and desktop widths. It no longer sits inside the horizontally scrolling table, where it could be off-screen on mobile.
- A temporary, uniquely tagged CDR verified that the populated report table renders one call and all 12 columns; the record was deleted immediately after the browser check.
- `case_list` keeps its legacy JSON keys for Freshdesk and reporter gender, but returns null for both because neither value exists in the current Holla models. A regression test verifies that the endpoint returns an empty result instead of a 500 on the current schema.
- The report date picker now loads the installed Moment and daterangepicker files from valid static paths; browser resource checks returned 200 and confirmed the picker initialized.
- All 114 Django templates compiled, and all first-party JavaScript files under `main/static` passed `node --check`.
- `manage.py check --deploy` reports five environment warnings in this local DEBUG/HTTP setup: DEBUG is enabled, HTTPS redirect and secure session/CSRF cookies are off, and HSTS is unset. These values must be verified in the actual TLS/proxy deployment; they are not evidence of the staging deployment’s configuration.
