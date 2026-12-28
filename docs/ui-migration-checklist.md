# UI Migration Checklist

Status tracks conversion to the Tailwind foundation. The repository has 113 HTML templates: 104 are in scope for the in-app UI; 7 email templates and 2 PDF/print templates are intentionally out of scope per the user’s direction. Shared and partial templates are listed too, so this is not a count of unique screens.

- [x] Tailwind v4 CLI dependency and Yarn lockfile
- [x] CSS build and watch scripts
- [x] Explicit scanning of Django templates and first-party JavaScript
- [x] Generated CSS linked from main and ticket shells
- [~] Shared semantic tokens and component styling applied to the main and ticket shells; Bootstrap compatibility remains while existing widgets and interactions depend on it
- [~] Sign-in and reset-password rebuilt with Tailwind utilities; dashboard empty states, error-page layouts, and ticket shell use the shared tokens. Responsive browser review is still in progress.
- [x] Sidebar active states now match exact named routes and route parameters; verified dashboard, sources, case list, escalation, reports, and settings paths.
- [x] Compile every Django template; repaired missing template filters and tag-library load
- [x] Existing Django suite: 56 tests pass after adding the missing ticket-notification setting and form, user edit, and profile access regression tests
- [~] OTP screen template compiled, but its routes remain disabled in the existing URL configuration. Routing and OTP policy were left unchanged.

## Current verification note

- `yarn css:build`: passed, including a rebuild after deleting the generated output.
- `git diff --check`: passed.
- Django template compile pass: 113 templates compiled with zero syntax/filter errors after correcting the audit findings.
- Django route smoke checks: login/reset returned 200 and the custom 404 returned 404. The Tailwind asset was served by the local server in the earlier runtime check.
- Django test suite: 56 passed after adding form metadata update/list, user edit, and profile access regression tests; tests were run with `TICKETTHREAD=1` to suppress external polling.
- Django `check`: passed with `DYLD_LIBRARY_PATH=/opt/homebrew/lib` so WeasyPrint can find the installed Homebrew GLib library.
- Django `runserver` and unauthenticated login page: started and returned HTTP 200 with that environment setting; Chrome headless rendered the login page. Authenticated page-by-page visual and workflow review remains pending; representative route checks do not mark every screen complete.
- Safe local page GET smoke pass: dashboard, cases, calls, sources, ticket, user, report, workforce, and form screens rendered with 200 responses. `/passwordreset/` redirected as expected for an authenticated user; `/sources/contacts/` is POST-only and returned 405. Email and Twitter source views logged unavailable local external services but returned 200; survey view returned 200 while logging that no survey record exists. These integrations/data conditions still need staging verification.
- Representative desktop and mobile rendering check (dashboard, cases, calls, WhatsApp, Facebook, email, tickets, users, reports, workforce, and forms): all returned the authenticated application shell and had no horizontal overflow at 390px or 1440px.
- WhatsApp short-screen follow-up: at 390×844, 756×469, 680×600, and 1440×900 there was no horizontal overflow. The composer is fully visible above the page footer at all four sizes after overriding the legacy global absolute positioning of HTML footers. The mobile drawer still opens, Escape closes it, and focus returns to the toggle.
- Latest post-change verification: `manage.py check` passed, all 56 Django tests passed, both first-party JavaScript files passed `node --check`, and `git diff --check` passed.
- Shared dialog accessibility check: case and survey dialogs now have distinct title IDs instead of colliding on every page; SMS, WhatsApp, and email dialogs have real, uniquely identified title headings. Rendered checks on user profile, form list, WhatsApp, SMS, email, and shifts found no duplicate IDs, missing `aria-labelledby` targets, or horizontal overflow at 390px and 1440px.
- Form metadata edit path: the view and rendered edit control have regression coverage; the current local database has no saved forms, so live browser verification covered the empty state and create dialog, not a populated edit dialog. Verify that interaction with staging data.
- Chrome mobile check: the sign-in screen rendered in the device-default theme at 390px with no horizontal overflow; the manual switch changed the theme and its accessible label. The navigation drawer opened, the focus moved into it, Tab stayed inside, and Escape closed it, restored focus, and removed the body scroll lock.
- Chrome desktop check: the main shell rendered at 1440px without horizontal overflow; the nav toggle changed the content offset between the expanded and collapsed states. Legacy hover behavior still affects the collapsed rail while the pointer is over it.
- `runserver` reports five unapplied migrations in `calls`, `main`, `sources`, `ticket`, and `users`. They were not applied during UI work because there is no verified database backup in this workspace.

## main (31 templates)

- [~] `main/templates/main/404.html`
- [~] `main/templates/main/500.html`
- [~] `main/templates/main/base.html`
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
- [~] `main/templates/main/edit-case.html` — connected the action/comment label to its textarea
- [ ] `main/templates/main/index.html`
- [ ] `main/templates/main/knowledge.html`
- [ ] `main/templates/main/locations.html`
- [ ] `main/templates/main/logs.html`
- [out of scope] `main/templates/main/pdf-case.html` — PDF/print template
- [~] `main/templates/main/profile.html` — replaced duplicate non-submitting profile forms with readable account details and an admin-only dialog using the existing user edit flow
- [ ] `main/templates/main/qaview-case.html`
- [ ] `main/templates/main/survey-form.html`
- [ ] `main/templates/main/tags.html`
- [ ] `main/templates/main/view-case.html`
- [ ] `main/templates/main/wall.html`
- [ ] `main/templates/main/whitelist.html`
- [ ] `main/templates/main/xwall.html`
- [~] `main/templates/registration/login.html`
- [~] `main/templates/registration/otp_view.html`
- [~] `main/templates/registration/reset_password.html`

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
- [~] `calls/templates/calls/results.html`
- [ ] `calls/templates/calls/review.html`
- [~] `calls/templates/calls/reviews.html`
- [ ] `calls/templates/calls/view.html`
- [ ] `calls/templates/calls/voicemail.html`

## sources (7 templates)

- [ ] `sources/templates/sources/email.html`
- [~] `sources/templates/sources/facebook.html` — removed fixed widths, escaped message text, and added an integration-aware empty state
- [~] `sources/templates/sources/sms.html` — shared inbox layout applied; full interaction/browser review pending
- [~] `sources/templates/sources/sources.html` — shared channel cards and responsive grid applied
- [~] `sources/templates/sources/telegram.html` — token-based table and empty state applied
- [~] `sources/templates/sources/twitter.html` — removed fixed widths, escaped message text, and added an integration-aware empty state
- [~] `sources/templates/sources/whatsapp.html` — shared inbox layout and short-screen composer sizing applied; responsive interaction review completed, remaining page-level audit pending

## ticket (19 templates)

- [ ] `ticket/templates/ticket/404.html`
- [ ] `ticket/templates/ticket/500.html`
- [~] `ticket/templates/ticket/base.html`
- [ ] `ticket/templates/ticket/dashboard.html`
- [out of scope] `ticket/templates/ticket/email/case_escalated.html` — email template
- [out of scope] `ticket/templates/ticket/email/case_escalation.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_created.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_created_customer.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_created_staff.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_resolved.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_updated.html` — email template
- [~] `ticket/templates/ticket/ticket_confirm_delete.html`
- [ ] `ticket/templates/ticket/ticket_detail.html`
- [ ] `ticket/templates/ticket/ticket_form.html`
- [ ] `ticket/templates/ticket/ticket_list.html`
- [out of scope] `ticket/templates/ticket/ticket_pdf.html` — PDF/print template
- [ ] `ticket/templates/ticket/tickets.html`
- [ ] `ticket/templates/ticket/ticketsx.html`
- [ ] `ticket/templates/ticket/view_ticket.html`

## users (5 templates)

- [~] `users/templates/users/edit.html` — fixed email/province/extension label associations and made Cancel close the edit dialog
- [ ] `users/templates/users/role_detail.html`
- [ ] `users/templates/users/role_form.html`
- [ ] `users/templates/users/roles.html`
- [~] `users/templates/users/users.html` — corrected invalid nested action markup, added 36px desktop/44px mobile icon actions, accessible action names and form labels, a styled empty state, and a working edit-form POST target; create dialog and list checked at desktop and mobile widths with no page overflow

## workforce (4 templates)

- [ ] `workforce/templates/workforce/index.html`
- [ ] `workforce/templates/workforce/offshifts.html`
- [ ] `workforce/templates/workforce/schedule.html`
- [~] `workforce/templates/workforce/shifts.html` — fixed start/end time label associations, made Cancel close the dialog, and gave its two dialogs distinct title IDs

## forms (4 templates)

- [ ] `forms/templates/forms/edit-field.html`
- [ ] `forms/templates/forms/form.html`
- [~] `forms/templates/forms/forms.html` — fixed the page title and create-dialog labels, added an empty state and required fields, and wired the existing edit control to update form metadata; create dialog checked on mobile and desktop, and metadata update/list have regression tests
- [ ] `forms/templates/forms/qa-form.html`

## reports (27 templates)

- [ ] `reports/templates/reports/agent-performance.html`
- [ ] `reports/templates/reports/agent-performancex.html`
- [~] `reports/templates/reports/agent-session.html`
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
- [~] `reports/templates/reports/hourly-stats.html`
- [~] `reports/templates/reports/interval-process.html`
- [ ] `reports/templates/reports/ivr-list.html`
- [~] `reports/templates/reports/language-stats.html`
- [ ] `reports/templates/reports/reports.html`
- [ ] `reports/templates/reports/stats-calls.html`
- [ ] `reports/templates/reports/survey.html`
- [ ] `reports/templates/reports/user-activity.html`
- [~] `reports/templates/reports/user-stats.html`
- [~] `reports/templates/reports/waitime.html`
- [ ] `reports/templates/reports/weekday-statistics.html`
