# UI Migration Checklist

Status tracks conversion to the Tailwind foundation. This checklist includes shared and partial templates; it does not imply every file is a standalone page.

- [x] Tailwind v4 CLI dependency and Yarn lockfile
- [x] CSS build and watch scripts
- [x] Explicit scanning of Django templates and first-party JavaScript
- [x] Generated CSS linked from main and ticket shells
- [ ] Full screen-by-screen migration and browser review

## Current verification note

- `yarn css:build`: passed, including a rebuild after deleting the generated output.
- `git diff --check`: passed.
- Django `check`: passed with `DYLD_LIBRARY_PATH=/opt/homebrew/lib` so WeasyPrint can find the installed Homebrew GLib library.
- Django `runserver` and unauthenticated login page: started and returned HTTP 200 with that environment setting; Chrome headless rendered the login page. Authenticated pages and full responsive/theme QA remain pending.

## main (31 templates)

- [ ] `main/templates/main/404.html`
- [ ] `main/templates/main/500.html`
- [ ] `main/templates/main/base.html`
- [ ] `main/templates/main/case-form copy.html`
- [ ] `main/templates/main/case-form.html`
- [ ] `main/templates/main/cases-disposed.html`
- [ ] `main/templates/main/cases.html`
- [ ] `main/templates/main/categories.html`
- [ ] `main/templates/main/choices.html`
- [ ] `main/templates/main/common/datatables.html`
- [ ] `main/templates/main/common/nav.html`
- [ ] `main/templates/main/configure.html`
- [ ] `main/templates/main/contacts.html`
- [ ] `main/templates/main/documentation.html`
- [ ] `main/templates/main/edit-case.html`
- [ ] `main/templates/main/index.html`
- [ ] `main/templates/main/knowledge.html`
- [ ] `main/templates/main/locations.html`
- [ ] `main/templates/main/logs.html`
- [ ] `main/templates/main/pdf-case.html`
- [ ] `main/templates/main/profile.html`
- [ ] `main/templates/main/qaview-case.html`
- [ ] `main/templates/main/survey-form.html`
- [ ] `main/templates/main/tags.html`
- [ ] `main/templates/main/view-case.html`
- [ ] `main/templates/main/wall.html`
- [ ] `main/templates/main/whitelist.html`
- [ ] `main/templates/main/xwall.html`
- [ ] `main/templates/registration/login.html`
- [ ] `main/templates/registration/otp_view.html`
- [ ] `main/templates/registration/reset_password.html`

## calls (16 templates)

- [ ] `calls/templates/calls/agentresults.html`
- [ ] `calls/templates/calls/analyze.html`
- [ ] `calls/templates/calls/analyzed.html`
- [ ] `calls/templates/calls/blacklist.html`
- [ ] `calls/templates/calls/callbacks.html`
- [ ] `calls/templates/calls/calls-filter.html`
- [ ] `calls/templates/calls/calls-voicemail.html`
- [ ] `calls/templates/calls/calls.html`
- [ ] `calls/templates/calls/live.html`
- [ ] `calls/templates/calls/qa-form.html`
- [ ] `calls/templates/calls/qa-not-configured.html`
- [ ] `calls/templates/calls/results.html`
- [ ] `calls/templates/calls/review.html`
- [ ] `calls/templates/calls/reviews.html`
- [ ] `calls/templates/calls/view.html`
- [ ] `calls/templates/calls/voicemail.html`

## sources (7 templates)

- [ ] `sources/templates/sources/email.html`
- [ ] `sources/templates/sources/facebook.html`
- [ ] `sources/templates/sources/sms.html`
- [ ] `sources/templates/sources/sources.html`
- [ ] `sources/templates/sources/telegram.html`
- [ ] `sources/templates/sources/twitter.html`
- [ ] `sources/templates/sources/whatsapp.html`

## ticket (19 templates)

- [ ] `ticket/templates/ticket/404.html`
- [ ] `ticket/templates/ticket/500.html`
- [ ] `ticket/templates/ticket/base.html`
- [ ] `ticket/templates/ticket/dashboard.html`
- [ ] `ticket/templates/ticket/email/case_escalated.html`
- [ ] `ticket/templates/ticket/email/case_escalation.html`
- [ ] `ticket/templates/ticket/email/ticket_created.html`
- [ ] `ticket/templates/ticket/email/ticket_created_customer.html`
- [ ] `ticket/templates/ticket/email/ticket_created_staff.html`
- [ ] `ticket/templates/ticket/email/ticket_resolved.html`
- [ ] `ticket/templates/ticket/email/ticket_updated.html`
- [ ] `ticket/templates/ticket/ticket_confirm_delete.html`
- [ ] `ticket/templates/ticket/ticket_detail.html`
- [ ] `ticket/templates/ticket/ticket_form.html`
- [ ] `ticket/templates/ticket/ticket_list.html`
- [ ] `ticket/templates/ticket/ticket_pdf.html`
- [ ] `ticket/templates/ticket/tickets.html`
- [ ] `ticket/templates/ticket/ticketsx.html`
- [ ] `ticket/templates/ticket/view_ticket.html`

## users (5 templates)

- [ ] `users/templates/users/edit.html`
- [ ] `users/templates/users/role_detail.html`
- [ ] `users/templates/users/role_form.html`
- [ ] `users/templates/users/roles.html`
- [ ] `users/templates/users/users.html`

## workforce (4 templates)

- [ ] `workforce/templates/workforce/index.html`
- [ ] `workforce/templates/workforce/offshifts.html`
- [ ] `workforce/templates/workforce/schedule.html`
- [ ] `workforce/templates/workforce/shifts.html`

## forms (4 templates)

- [ ] `forms/templates/forms/edit-field.html`
- [ ] `forms/templates/forms/form.html`
- [ ] `forms/templates/forms/forms.html`
- [ ] `forms/templates/forms/qa-form.html`

## reports (27 templates)

- [ ] `reports/templates/reports/agent-performance.html`
- [ ] `reports/templates/reports/agent-performancex.html`
- [ ] `reports/templates/reports/agent-session.html`
- [ ] `reports/templates/reports/agent-statistics.html`
- [ ] `reports/templates/reports/calls-pivot.html`
- [ ] `reports/templates/reports/calls-stats-ivr.html`
- [ ] `reports/templates/reports/calls-stats.html`
- [ ] `reports/templates/reports/calls.html`
- [ ] `reports/templates/reports/cases-pivot.html`
- [ ] `reports/templates/reports/cases.html`
- [ ] `reports/templates/reports/cdr-details.html`
- [ ] `reports/templates/reports/custom-reports.html`
- [ ] `reports/templates/reports/daily-statistics.html`
- [ ] `reports/templates/reports/escalatedcases.html`
- [ ] `reports/templates/reports/general.html`
- [ ] `reports/templates/reports/hourly-statistics.html`
- [ ] `reports/templates/reports/hourly-stats.html`
- [ ] `reports/templates/reports/interval-process.html`
- [ ] `reports/templates/reports/ivr-list.html`
- [ ] `reports/templates/reports/language-stats.html`
- [ ] `reports/templates/reports/reports.html`
- [ ] `reports/templates/reports/stats-calls.html`
- [ ] `reports/templates/reports/survey.html`
- [ ] `reports/templates/reports/user-activity.html`
- [ ] `reports/templates/reports/user-stats.html`
- [ ] `reports/templates/reports/waitime.html`
- [ ] `reports/templates/reports/weekday-statistics.html`
