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
- [x] Existing Django suite: 59 tests pass after adding regression coverage for form metadata, user edit/profile access, ticket filters, and off-day updates
- [~] OTP screen template compiled, but its routes remain disabled in the existing URL configuration. Routing and OTP policy were left unchanged.

## Current verification note

- `yarn css:build`: passed, including a rebuild after deleting the generated output.
- `git diff --check`: passed.
- Django template compile pass: 113 templates compiled with zero syntax/filter errors after correcting the audit findings.
- Django route smoke checks: login/reset returned 200 and the custom 404 returned 404. The Tailwind asset was served by the local server in the earlier runtime check.
- Django test suite: 59 passed after adding form metadata update/list, user edit/profile access, ticket filter, and off-day update regression tests; tests were run with `TICKETTHREAD=1` to suppress external polling.
- Django `check`: passed with `DYLD_FALLBACK_LIBRARY_PATH` including Homebrew GLib/Pango/Cairo so WeasyPrint can load its native libraries.
- Django `runserver` and unauthenticated login page: started and returned HTTP 200 with that environment setting; Chrome headless rendered the login page. Authenticated page-by-page visual and workflow review remains pending; representative route checks do not mark every screen complete.
- Safe local page GET smoke pass: dashboard, cases, calls, sources, ticket, user, report, workforce, and form screens rendered with 200 responses. `/passwordreset/` redirected as expected for an authenticated user; `/sources/contacts/` is POST-only and returned 405. Email and Twitter source views logged unavailable local external services but returned 200; survey view returned 200 while logging that no survey record exists. These integrations/data conditions still need staging verification.
- Representative desktop and mobile rendering check (dashboard, cases, calls, WhatsApp, Facebook, email, tickets, users, reports, workforce, and forms): all returned the authenticated application shell and had no horizontal overflow at 390px or 1440px.
- WhatsApp short-screen follow-up: at 390×844, 756×469, 680×600, and 1440×900 there was no horizontal overflow. The composer is fully visible above the page footer at all four sizes after overriding the legacy global absolute positioning of HTML footers. The mobile drawer still opens, Escape closes it, and focus returns to the toggle.
- Latest post-change verification: `manage.py check` passed, all 59 Django tests passed, all 113 templates compiled, both checked first-party JavaScript files passed `node --check`, Tailwind rebuilt, and `git diff --check` passed.
- Shared dialog accessibility check: case and survey dialogs now have distinct title IDs instead of colliding on every page; SMS, WhatsApp, and email dialogs have real, uniquely identified title headings. Rendered checks on user profile, form list, WhatsApp, SMS, email, and shifts found no duplicate IDs, missing `aria-labelledby` targets, or horizontal overflow at 390px and 1440px.
- Form metadata edit path: the view and rendered edit control have regression coverage; the current local database has no saved forms, so live browser verification covered the empty state and create dialog, not a populated edit dialog. Verify that interaction with staging data.
- Additional active-page DOM audit found and corrected duplicate ticket filter IDs, an unnamed ticket detail dialog, duplicate report table/filter/timer IDs, and the off-shifts dialog that posted fields the view did not accept. Ticket filters now use real model choices and supported query fields; off days remain editable through the existing checkboxes. Regression tests cover ticket filters and off-day updates.
- Runtime verification: 33 core page routes were revisited at 390px and 1440px after those fixes. The rendered pages had no horizontal overflow, duplicate IDs, or dangling `aria-labelledby` references. Ticket filter options were confirmed in the browser; the local database has no active agents, so the off-day table had no rows to exercise live.
- Settings/knowledge follow-up: settings had duplicate tab, endpoint, codec checkbox, and modal-title IDs (including a codec label pointing at the wrong checkbox); those controls now have unique IDs and corrected label targets. Endpoint and trunk context/transport fields now have connected labels too. The knowledge topic heading and editor field no longer share an ID, and its detail-loading script targets the heading ID.
- Settings browser check: the Endpoints and Trunks tabs switch correctly; the endpoint dialog opens with a valid title reference and connected ID label, no duplicate IDs, and no overflow at the current 390px viewport. Active tab colors match the theme brand in device-default dark and manually selected light mode.
- Wallboard pass found the Agent Status and Queue Calls tables sharing the same ID. They now have separate IDs; both mobile and desktop render without page overflow.
- Latest mobile and desktop pass confirmed no overflow or duplicate IDs on Settings, Contacts, Knowledge, and Wallboard. Endpoint/trunk row controls were misleading “Edit” actions wired to the endpoint-create dialog; they are now disabled and named because this backend has no update operation. Contacts address/town and Knowledge attachment controls have connected labels. Both telephony auth password fields are now masked and labelled.
- The shared in-call icon actions now expose explicit accessible names. Settings still has six such controls in the hidden shared call widget; they were confirmed to be unrelated to the disabled endpoint/trunk rows.
- Knowledge now shows a clear no-selection message when there are no saved topics; before this, the page requested `/knowledge/undefined/` on an empty database.
- Navigation accessibility pass: icon-only sidebar links now expose their translated labels, collapse toggles announce their controlled panel, the decorative clock is no longer an empty link, and the notification icon has a name. This pass adds no visual styling; drawer keyboard behavior is covered by the earlier runtime check.
- Targeted control-name pass found the shared case-search icon button, in-app email compose fields, and rich-text editor link/image controls were missing accessible labels. They now have explicit names; the email integration remains a staging check because its local mail service is unavailable.
- Chrome mobile check: the sign-in screen rendered in the device-default theme at 390px with no horizontal overflow; the manual switch changed the theme and its accessible label. The navigation drawer opened, the focus moved into it, Tab stayed inside, and Escape closed it, restored focus, and removed the body scroll lock.
- Chrome desktop check: the main shell rendered at 1440px without horizontal overflow; the nav toggle changed the content offset between the expanded and collapsed states. Legacy hover behavior still affects the collapsed rail while the pointer is over it.
- `runserver` reports five unapplied migrations in `calls`, `main`, `sources`, `ticket`, and `users`. They were not applied during UI work because there is no verified database backup in this workspace.

## main (31 templates)

- [~] `main/templates/main/404.html`
- [~] `main/templates/main/500.html`
- [~] `main/templates/main/base.html`
- [~] `main/templates/main/case-form copy.html` — named the icon-only in-call actions
- [~] `main/templates/main/case-form.html` — added a screen-reader name to the shared case-search icon button and gave the global case dialog a distinct title ID
- [ ] `main/templates/main/cases-disposed.html`
- [ ] `main/templates/main/cases.html`
- [ ] `main/templates/main/categories.html`
- [ ] `main/templates/main/choices.html`
- [ ] `main/templates/main/common/datatables.html`
- [~] `main/templates/main/common/nav.html` — added accessible names to icon-only navigation links, expanded-state metadata to sidebar disclosure links, and removed an empty clock link; no visual styling changed
- [~] `main/templates/main/configure.html` — made endpoint/trunk controls and modal titles unique, separated its tabs from the globally included case dialog tabs, corrected the G.722 checkbox label target, and connected context/transport labels
- [~] `main/templates/main/contacts.html` — connected postal address and town labels
- [ ] `main/templates/main/documentation.html`
- [~] `main/templates/main/edit-case.html` — connected the action/comment label to its textarea
- [ ] `main/templates/main/index.html`
- [~] `main/templates/main/knowledge.html` — separated heading/input IDs, guarded the no-topic state, and labelled the attachment input
- [ ] `main/templates/main/locations.html`
- [ ] `main/templates/main/logs.html`
- [out of scope] `main/templates/main/pdf-case.html` — PDF/print template
- [~] `main/templates/main/profile.html` — replaced duplicate non-submitting profile forms with readable account details and an admin-only dialog using the existing user edit flow
- [ ] `main/templates/main/qaview-case.html`
- [ ] `main/templates/main/survey-form.html`
- [ ] `main/templates/main/tags.html`
- [ ] `main/templates/main/view-case.html`
- [~] `main/templates/main/wall.html` — gave the Agent Status and Queue Calls tables separate IDs after the live wallboard scan found a collision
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

- [~] `sources/templates/sources/email.html` — added explicit labels to the in-app email compose fields and gave the compose dialog a real title target; local mail service still needs staging verification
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
- [~] `ticket/templates/ticket/tickets.html` — connected the filter controls to the list view’s ticket, status, priority, and SLA fields; fixed duplicated filter IDs and the missing ticket detail dialog title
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
- [~] `workforce/templates/workforce/offshifts.html` — removed a dead “New Shift” dialog that submitted unsupported fields and referenced an undefined handler; kept the working off-day checkbox workflow and fixed error feedback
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
- [~] `reports/templates/reports/cases-pivot.html` — gave its category filters IDs distinct from the shared case dialog controls
- [ ] `reports/templates/reports/cases.html`
- [ ] `reports/templates/reports/cdr-details.html`
- [ ] `reports/templates/reports/custom-reports.html`
- [ ] `reports/templates/reports/daily-statistics.html`
- [ ] `reports/templates/reports/escalatedcases.html`
- [~] `reports/templates/reports/general.html` — made four report table IDs unique while retaining shared table initialization
- [ ] `reports/templates/reports/hourly-statistics.html`
- [~] `reports/templates/reports/hourly-stats.html`
- [~] `reports/templates/reports/interval-process.html`
- [ ] `reports/templates/reports/ivr-list.html`
- [~] `reports/templates/reports/language-stats.html`
- [~] `reports/templates/reports/reports.html` — separated its call timer ID from the globally included case dialog timer
- [ ] `reports/templates/reports/stats-calls.html`
- [ ] `reports/templates/reports/survey.html`
- [ ] `reports/templates/reports/user-activity.html`
- [~] `reports/templates/reports/user-stats.html`
- [~] `reports/templates/reports/waitime.html`
- [ ] `reports/templates/reports/weekday-statistics.html`
