# Holla UI overhaul progress checklist

Source: user-provided `design-system.md`, analyzed in `docs/design-system-analysis.md`. Scope: in-app screens only; email and PDF/print templates are excluded.

**Status note:** This is the original design-foundation inventory. Its checked template items mean shared tokens/styles were wired in, not that every route has passed final visual and workflow review. The active page-by-page status is [`ui-migration-checklist.md`](./ui-migration-checklist.md); the UI overhaul is still in progress.

## Foundation

- [x] Define semantic colors, typography fallbacks, spacing, radii, borders, shadows, control sizing, status tokens and focus states.
- [x] Add device-default light/dark behavior with a remembered manual override.
- [x] Restyle shared navigation, page frame, cards, tables, forms, buttons, dialogs, status chips and dropdowns.
- [x] Apply the shared system to the main and ticket shells, auth screens, OTP, password reset and error pages.
- [x] Add accessible empty states for Telegram records and unconfigured call QA.
- [x] Fix the off-screen source chat pane and dashboard SQLite-only query errors found during route verification.
- [x] Keep zoom enabled and add visible keyboard focus styling.

## Verification

- [x] Django system check: no issues.
- [x] Route smoke check (20 routes across dashboard, calls, ticketing, sources, QA, forms, users, reports, workforce and wallboard): all returned HTTP 200 with the local admin test client.
- [x] Render and inspect login, dashboard, ticket list, theme toggle and the initial source messaging state in Chrome.
- [ ] Finish rendered visual checks for every page and mobile breakpoint. Chrome capture timed out during the final source-pane pass; the remaining pages were checked through Django route rendering.
- [x] Run `manage.py test`: the current suite has 70 passing tests. Passing tests do not replace the still-pending rendered review of every screen.

## Template inventory

Shared-base templates receive the design foundation through `main/base.html`; ticket pages use their respective main or ticket shell. `[x]` means the visual foundation is wired in, not that every screen has had a final screenshot review.

### main (30)

- [x] `main/404.html`
- [x] `main/500.html`
- [x] `main/base.html`
- [x] `main/case-form copy.html`
- [x] `main/case-form.html`
- [x] `main/cases-disposed.html`
- [x] `main/cases.html`
- [x] `main/categories.html`
- [x] `main/choices.html`
- [x] `main/common/datatables.html`
- [x] `main/common/nav.html`
- [x] `main/configure.html`
- [x] `main/contacts.html`
- [x] `main/documentation.html`
- [x] `main/edit-case.html`
- [x] `main/index.html`
- [x] `main/knowledge.html`
- [x] `main/locations.html`
- [x] `main/logs.html`
- [x] `main/profile.html`
- [x] `main/qaview-case.html`
- [x] `main/survey-form.html`
- [x] `main/tags.html`
- [x] `main/view-case.html`
- [x] `main/wall.html`
- [x] `main/whitelist.html`
- [x] `main/xwall.html`
- [x] `registration/login.html`
- [x] `registration/otp_view.html`
- [x] `registration/reset_password.html`

### calls (16)

- [x] `calls/agentresults.html`
- [x] `calls/analyze.html`
- [x] `calls/analyzed.html`
- [x] `calls/blacklist.html`
- [x] `calls/callbacks.html`
- [x] `calls/calls-filter.html`
- [x] `calls/calls-voicemail.html`
- [x] `calls/calls.html`
- [x] `calls/live.html`
- [x] `calls/qa-form.html`
- [x] `calls/qa-not-configured.html`
- [x] `calls/results.html`
- [x] `calls/review.html`
- [x] `calls/reviews.html`
- [x] `calls/view.html`
- [x] `calls/voicemail.html`

### users (3)

- [x] `users/edit.html`
- [x] `users/roles.html`
- [x] `users/users.html`

### reports (27)

- [x] `reports/agent-performance.html`
- [x] `reports/agent-performancex.html`
- [x] `reports/agent-session.html`
- [x] `reports/agent-statistics.html`
- [x] `reports/calls-pivot.html`
- [x] `reports/calls-stats-ivr.html`
- [x] `reports/calls-stats.html`
- [x] `reports/calls.html`
- [x] `reports/cases-pivot.html`
- [x] `reports/cases.html`
- [x] `reports/cdr-details.html`
- [x] `reports/custom-reports.html`
- [x] `reports/daily-statistics.html`
- [x] `reports/escalatedcases.html`
- [x] `reports/general.html`
- [x] `reports/hourly-statistics.html`
- [x] `reports/hourly-stats.html`
- [x] `reports/interval-process.html`
- [x] `reports/ivr-list.html`
- [x] `reports/language-stats.html`
- [x] `reports/reports.html`
- [x] `reports/stats-calls.html`
- [x] `reports/survey.html`
- [x] `reports/user-activity.html`
- [x] `reports/user-stats.html`
- [x] `reports/waitime.html`
- [x] `reports/weekday-statistics.html`

### workforce (4)

- [x] `workforce/index.html`
- [x] `workforce/offshifts.html`
- [x] `workforce/schedule.html`
- [x] `workforce/shifts.html`

### sources (7)

- [x] `sources/email.html`
- [x] `sources/facebook.html`
- [x] `sources/sms.html`
- [x] `sources/sources.html`
- [x] `sources/telegram.html`
- [x] `sources/twitter.html`
- [x] `sources/whatsapp.html`

### forms (4)

- [x] `forms/edit-field.html`
- [x] `forms/form.html`
- [x] `forms/forms.html`
- [x] `forms/qa-form.html`

### ticket (18)

- [x] `ticket/404.html`
- [x] `ticket/500.html`
- [x] `ticket/base.html`
- [x] `ticket/dashboard.html`
- [x] `ticket/email/case_escalated.html`
- [x] `ticket/email/case_escalation.html`
- [x] `ticket/email/ticket_created.html`
- [x] `ticket/email/ticket_created_customer.html`
- [x] `ticket/email/ticket_created_staff.html`
- [x] `ticket/email/ticket_resolved.html`
- [x] `ticket/email/ticket_updated.html`
- [x] `ticket/ticket_confirm_delete.html`
- [x] `ticket/ticket_detail.html`
- [x] `ticket/ticket_form.html`
- [x] `ticket/ticket_list.html`
- [x] `ticket/tickets.html`
- [x] `ticket/ticketsx.html`
- [x] `ticket/view_ticket.html`

## Implementation notes

- Semantic status colors retain their meaning across themes; chart series remain independent.
- `sources/telegram.html`, previously missing from the checkout, now renders the existing Telegram reference list. Ingestion remains unchanged.
- The ticket create route now has a working shared-shell form; the QA review route shows a clear setup state when no review form exists.
- Quicksand is not bundled in the checkout, so the stylesheet uses the specified family name with system fallbacks. The ticket shell retains its existing Bootstrap 5 and Bootstrap Icons CDN links.
- The local dashboard uses ORM queries for hour buckets and form score summaries, so its screen works on the SQLite development database and PostgreSQL.
