# UI Migration Checklist

Status tracks conversion to the Tailwind foundation. The repository currently has 114 HTML templates. Email and PDF/print templates remain out of scope per the user’s direction; shared and partial templates are listed too, so this is not a count of unique screens. The in-app migration and full visual review are still in progress.

- [x] Tailwind v4 CLI dependency and Yarn lockfile
- [x] CSS build and watch scripts
- [x] Explicit scanning of Django templates and first-party JavaScript
- [x] Generated CSS linked from main and ticket shells
- [~] Shared semantic tokens and component styling applied to the main and ticket shells; Bootstrap compatibility remains while existing widgets and interactions depend on it
- [~] Sign-in and reset-password rebuilt with Tailwind utilities; dashboard empty states, error-page layouts, and ticket shell use the shared tokens. Responsive browser review is still in progress.
- [x] Sidebar active states now match exact named routes and route parameters; verified dashboard, sources, case list, escalation, reports, and settings paths.
- [x] Compile every Django template; repaired missing template filters and tag-library load
- [x] Latest full Django suite: 106 tests pass, including ticket, user-permission, calendar-event, shift, off-day, Forms, and report-range regression coverage
- [~] OTP screen template compiled, but its routes remain disabled in the existing URL configuration. Routing and OTP policy were left unchanged.

## Current verification note

- `yarn css:build`: passed, including a rebuild after deleting the generated output.
- `git diff --check`: passed.
- Django template compilation is due to be rerun for the current set of 114 templates after the report-template update.
- Django route smoke checks: login/reset returned 200 and the custom 404 returned 404. The Tailwind asset was served by the local server in the earlier runtime check.
- Latest Django test suite: 106 passed. Local tests still log the unavailable email server and an incomplete ticket-sync URL; those integrations require staging validation.
- Django `check`: passed with `DYLD_FALLBACK_LIBRARY_PATH` including Homebrew GLib/Pango/Cairo so WeasyPrint can load its native libraries.
- Django `runserver` and unauthenticated login page: started and returned HTTP 200 with that environment setting; Chrome headless rendered the login page. Authenticated page-by-page visual and workflow review remains pending; representative route checks do not mark every screen complete.
- Safe local page GET smoke pass: dashboard, cases, calls, sources, ticket, user, report, workforce, and form screens rendered with 200 responses. `/passwordreset/` redirected as expected for an authenticated user; `/sources/contacts/` is POST-only and returned 405. Email and Twitter source views logged unavailable local external services but returned 200; survey view returned 200 while logging that no survey record exists. These integrations/data conditions still need staging verification.
- Representative desktop and mobile rendering check (dashboard, cases, calls, WhatsApp, Facebook, email, tickets, users, reports, workforce, and forms): all returned the authenticated application shell and had no horizontal overflow at 390px or 1440px.
- WhatsApp short-screen follow-up: at 390×844, 756×469, 680×600, and 1440×900 there was no horizontal overflow. The composer is fully visible above the page footer at all four sizes after overriding the legacy global absolute positioning of HTML footers. The mobile drawer still opens, Escape closes it, and focus returns to the toggle.
- The shared report catalog now links its visible metric labels to data-backed reports. The new report screen and legacy daily/hourly/weekday/CDR routes render; report styles were checked in dark and light themes at 390px and 1440px. Empty report states remain visible outside the horizontally scrolling table on small screens. All 27 authenticated report routes returned successfully in an empty-data smoke sweep. Full suite: 106 tests passed; report suite: 12 passed; CSS build and Django system check passed.
- Earlier verification records below describe the state at those checkpoints; the latest totals above supersede their test/template counts.
- User/workforce follow-up: direct user-management writes now require an administrator, account admin status follows the chosen Administrator role instead of being forced true, inactive users remain listed so they can be re-enabled, and role names reject case-insensitive duplicates. The calendar uses saved API events and real start/end times; shift create/edit checks overlap and time order, and delete now asks for confirmation before the supported delete request. Schedule/off-day screens handle non-list historical off-day values safely. User/workforce pages were revisited at 390px and 1440px; a saved temporary calendar event appeared in the calendar; shift edit values and confirmed-delete prompt were checked at both widths. Focused user/workforce suite: 24 tests pass.
- Forms follow-up: creation/edit parent binding, boolean control state, same-form relationship validation, preview, POST-only status updates, and the active QA HTML endpoint are covered by 10 tests; browser checks at 390px and 1440px found no overflow or duplicate IDs.
- Reports follow-up: all active date-range endpoints now reject malformed/reversed ranges with 400 responses instead of raising server errors; a missing survey configuration displays an empty state; the per-user activity route now applies its user ID. The legacy daily/hourly/weekday/CDR detail routes render templates without the data those templates expect, and the report catalog contains many metric links that point to unrelated generic reports; these need product/contract decisions before replacement.
- Local runtime limitations remain explicit: PDF export works when the documented Homebrew GLib/Pango library path is exported; the ticket PDF suite passes in that environment. Email tests log a refused local mail connection; ticket sync logs that its API base URL is unset. Those integrations need service configuration and staging credentials to validate fully.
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
- Cases and Disposed Cases pass: filter controls have associated labels, mobile table regions are keyboard-scrollable with a visible swipe hint, and Cases now reports loading, empty, and retryable failure states. Dynamic case values are inserted as text nodes; a mocked response containing image/SVG markup created zero injected elements. A rapid filter change aborts the previous request.
- Categories pass: the create dialog labels its fields, exposes the comma-separated name behavior, validates the 100-character limit, and has working Cancel/close controls. Duplicate and invalid-parent responses now return clear JSON, including partial-success counts; create/duplicate/validation behavior is covered by tests. The modal opened and closed correctly at mobile and desktop widths.
- Shared dialog state now follows visibility: open modals expose `aria-hidden="false"` and `aria-modal="true"`, then return to hidden state on close. Case details and category dialogs were verified open and closed in the browser.
- Locations now edits the actual five location model fields, rejects blank provinces and duplicate paths, filters blank children from cascading options, and shows an empty state. The template no longer advertises fake Import/Edit/View/Delete actions that had no implementation. Location create, duplicate, required-field, and hierarchy option behavior is covered by tests.
- Documentation now presents only the two PDFs that exist in static storage, with clear headings, token-based cards, and safe new-tab links. Logs now has a named, keyboard-scrollable token surface with wrapped long lines and a useful empty state instead of a black full-page text dump.
- Agent whitelist now displays the model's actual creator and creation time, includes all supported model fields in a labelled create dialog, and removes enable/edit buttons that have no backend action. Its POST validates required phone and model field lengths; create and validation behavior is covered by regression tests.
- Case detail and QA detail partials now stack reporter metadata on narrow screens and no longer force an oversized minimum height inside a dialog. Attachment links opened in a new tab use `noopener noreferrer`. The shared survey dialog's Cancel control now closes the dialog explicitly.
- The shared case form now has an accessible modal title, labelled disposition and historical search controls, associated field labels, and a working Cancel close action. Historical case results and errors are built with text nodes rather than inserting API data as HTML.
- Call screens were revisited at 390px and 1440px. The shared case dialog opens with named fields and closes cleanly; call filter controls have accessible names; repeated QA dialog titles no longer collide. QA Analyze and Results show a setup message instead of returning 500 when the two expected forms are absent. The local database has no QA forms or call records, so populated review workflows remain staging-dependent.
- `calls/callbacks.html`, `calls/calls-voicemail.html`, and `calls/review.html` have no reachable route/render flow. The `qadir` URL pattern is shadowed by the earlier identical `qa/<str:action>/` pattern. They are marked unreachable rather than represented as supported screens.
- The `choices.html` file has no URL pattern or navigation link. It is an unused legacy template, not a reachable in-app page; no placeholder actions were made live.
- The Freshdesk `tags.html` template also has no URL pattern or navigation link. Its sync/current-category scripts target legacy behavior and are not reachable through this app; no incomplete legacy screen is presented as a supported workflow.
- Navigation accessibility pass: icon-only sidebar links now expose their translated labels, collapse toggles announce their controlled panel, the decorative clock is no longer an empty link, and the notification icon has a name. This pass adds no visual styling; drawer keyboard behavior is covered by the earlier runtime check.
- Targeted control-name pass found the shared case-search icon button, in-app email compose fields, and rich-text editor link/image controls were missing accessible labels. They now have explicit names; the email integration remains a staging check because its local mail service is unavailable.
- Chrome mobile check: the sign-in screen rendered in the device-default theme at 390px with no horizontal overflow; the manual switch changed the theme and its accessible label. The navigation drawer opened, the focus moved into it, Tab stayed inside, and Escape closed it, restored focus, and removed the body scroll lock.
- Chrome desktop check: the main shell rendered at 1440px without horizontal overflow; the nav toggle changed the content offset between the expanded and collapsed states. Legacy hover behavior still affects the collapsed rail while the pointer is over it.
- Five previously pending migrations in `calls`, `main`, `sources`, `ticket`, and `users` were first applied to a copied SQLite database; schema changes passed and the application/data counts remained intact. A pre-migration SQLite backup was then made at `/tmp/holla-pre-migration-backup.sqlite3`, the same migrations were applied locally, and `migrate --plan` is now clear. PostgreSQL migration execution remains pending a reachable service.

## main (31 templates)

- [~] `main/templates/main/404.html`
- [~] `main/templates/main/500.html`
- [~] `main/templates/main/base.html`
- [~] `main/templates/main/case-form copy.html` — named the icon-only in-call actions
- [~] `main/templates/main/case-form.html` — added a screen-reader name to the shared case-search icon button and gave the global case dialog a distinct title ID
- [~] `main/templates/main/cases-disposed.html` — labelled date filter and audio player, added a load/error state for recordings, and added a keyboard-scrollable table region
- [~] `main/templates/main/cases.html` — labelled filters; added loading, empty, and retry states; made async case rendering safe and latest-filter aware; verified a malicious mock response renders as text
- [~] `main/templates/main/categories.html` — labelled the create form, fixed Cancel/close, and exposed accessible delete actions; backend category create now reports duplicates and validation errors clearly
- [out of scope] `main/templates/main/choices.html` — no URL pattern or navigation link; legacy template is not a reachable in-app screen
- [ ] `main/templates/main/common/datatables.html`
- [~] `main/templates/main/common/nav.html` — added accessible names to icon-only navigation links, expanded-state metadata to sidebar disclosure links, and removed an empty clock link; no visual styling changed
- [~] `main/templates/main/configure.html` — made endpoint/trunk controls and modal titles unique, separated its tabs from the globally included case dialog tabs, corrected the G.722 checkbox label target, and connected context/transport labels
- [~] `main/templates/main/contacts.html` — connected postal address and town labels
- [~] `main/templates/main/documentation.html` — rebuilt the manual links as accessible token-based document cards
- [~] `main/templates/main/edit-case.html` — connected the action/comment label to its textarea
- [~] `main/templates/main/index.html` — checked empty-state cards on mobile and desktop; local database has no call or case data for populated-chart verification
- [~] `main/templates/main/knowledge.html` — separated heading/input IDs, guarded the no-topic state, and labelled the attachment input
- [~] `main/templates/main/locations.html` — rebuilt the form around actual location hierarchy fields and removed non-working controls; create path covered by tests
- [~] `main/templates/main/logs.html` — added a page heading, wrapped log viewer, and empty state
- [out of scope] `main/templates/main/pdf-case.html` — PDF/print template
- [~] `main/templates/main/profile.html` — replaced duplicate non-submitting profile forms with readable account details and an admin-only dialog using the existing user edit flow
- [~] `main/templates/main/qaview-case.html` — removed dialog-height forcing and stacked case metadata on narrow screens
- [~] `main/templates/main/survey-form.html` — gave the shared dialog a focusable root and made Cancel close it
- [out of scope] `main/templates/main/tags.html` — legacy Freshdesk template has no URL pattern or navigation entry
- [~] `main/templates/main/view-case.html` — removed dialog-height forcing, stacked case metadata, and secured new-tab attachment links
- [~] `main/templates/main/wall.html` — gave the Agent Status and Queue Calls tables separate IDs after the live wallboard scan found a collision
- [~] `main/templates/main/whitelist.html` — fixed creator/date fields, added an accessible create form with all model fields, and removed unsupported row actions; POST validation is covered by tests
- [out of scope] `main/templates/main/xwall.html` — only render call is behind a statistics route that returns JSON for every non-empty route parameter; the active wallboard uses `main/wall.html`
- [~] `main/templates/registration/login.html`
- [~] `main/templates/registration/otp_view.html`
- [~] `main/templates/registration/reset_password.html`

## calls (16 templates)

- [~] `calls/templates/calls/agentresults.html` — call date and agent filters named; fixed duplicate QA dialog title
- [~] `calls/templates/calls/analyze.html` — call date filter named; missing QA configuration now routes to a setup state
- [~] `calls/templates/calls/analyzed.html` — route reviewed at mobile and desktop widths; empty-data state verified
- [~] `calls/templates/calls/blacklist.html` — added semantic table headers, a keyboard-scrollable mobile region, and labelled touch-sized status controls
- [out of scope] `calls/templates/calls/callbacks.html` — no route or render path
- [~] `calls/templates/calls/calls-filter.html` — named date range control and reviewed responsive layout
- [out of scope] `calls/templates/calls/calls-voicemail.html` — no route or render path
- [~] `calls/templates/calls/calls.html` — named filter controls and reviewed responsive layout
- [~] `calls/templates/calls/live.html` — named date filter and reviewed responsive layout; live call data requires telephony staging
- [~] `calls/templates/calls/qa-form.html` — unique dialog title and field/score labels, responsive content height, named recording control
- [~] `calls/templates/calls/qa-not-configured.html` — now handles both review and analysis setup gaps
- [~] `calls/templates/calls/results.html` — named filters and verified empty-configuration response; QA modal title is unique
- [out of scope] `calls/templates/calls/review.html` — no reachable route/render path
- [~] `calls/templates/calls/reviews.html` — named filters and responsive route review; empty review list shown without QA data
- [~] `calls/templates/calls/view.html` — case-specific QA detail is reachable through the QA view action; data-backed review needs staging records
- [~] `calls/templates/calls/voicemail.html` — named filters and reviewed responsive layout; recording playback needs local telephony files or staging

## sources (7 templates)

- [~] `sources/templates/sources/email.html` — added explicit labels to the in-app email compose fields and gave the compose dialog a real title target; local mail service still needs staging verification
- [~] `sources/templates/sources/facebook.html` — removed fixed widths, escaped message text, and added an integration-aware empty state
- [~] `sources/templates/sources/sms.html` — shared inbox layout applied; full interaction/browser review pending
- [~] `sources/templates/sources/sources.html` — shared channel cards and responsive grid applied
- [~] `sources/templates/sources/telegram.html` — token-based table and empty state applied
- [~] `sources/templates/sources/twitter.html` — removed fixed widths, escaped message text, and added an integration-aware empty state
- [~] `sources/templates/sources/whatsapp.html` — shared inbox layout and short-screen composer sizing applied; responsive interaction review completed, remaining page-level audit pending

## ticket (19 templates)

- [out of scope] `ticket/templates/ticket/404.html` — no active error handler references this legacy shell
- [out of scope] `ticket/templates/ticket/500.html` — no active error handler references this legacy shell
- [out of scope] `ticket/templates/ticket/base.html` — legacy Bootstrap shell is referenced only by inactive templates
- [x] `ticket/templates/ticket/dashboard.html` — replaced placeholder metrics with live counts and recent records; empty state included
- [out of scope] `ticket/templates/ticket/email/case_escalated.html` — email template
- [out of scope] `ticket/templates/ticket/email/case_escalation.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_created.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_created_customer.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_created_staff.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_resolved.html` — email template
- [out of scope] `ticket/templates/ticket/email/ticket_updated.html` — email template
- [x] `ticket/templates/ticket/ticket_confirm_delete.html` — aligned confirmation page with the shared shell and canonical ticket fields
- [out of scope] `ticket/templates/ticket/ticket_detail.html` — stale template; no view references it
- [x] `ticket/templates/ticket/ticket_form.html` — create and update use one labelled ModelForm flow with category and status fields
- [out of scope] `ticket/templates/ticket/ticket_list.html` — stale template; no view references it
- [out of scope] `ticket/templates/ticket/ticket_pdf.html` — PDF/print template
- [x] `ticket/templates/ticket/tickets.html` — direct actions, real filters, pagination, responsive table region, and empty state
- [out of scope] `ticket/templates/ticket/ticketsx.html` — stale template; no view references it
- [x] `ticket/templates/ticket/view_ticket.html` — full detail page with canonical fields, replies, internal-note privacy, and attachments

## users (5 templates)

- [x] `users/templates/users/edit.html` — unique edit field IDs prevent collisions with the still-present create form; labels remain connected and Cancel closes the dialog
- [x] `users/templates/users/role_detail.html` — readable role summary, active-user list, and empty state
- [x] `users/templates/users/role_form.html` — labelled fields, retained validation messages/values, and clear cancel/save actions
- [x] `users/templates/users/roles.html` — consistent role list, admin-only create/edit actions, and empty state
- [x] `users/templates/users/users.html` — corrected nested action markup, accessible action names/form labels, empty state, and edit target; shows disabled accounts so the enable action is reachable

## workforce (4 templates)

- [x] `workforce/templates/workforce/index.html` — calendar now loads persisted API events, waits for page results, and shows empty/error states rather than stale hard-coded demo events
- [x] `workforce/templates/workforce/offshifts.html` — kept the supported checkbox flow, added keyboard-scroll and empty states, and restores the checkbox when a save fails
- [x] `workforce/templates/workforce/schedule.html` — responsive keyboard-scroll schedule table with agent/day headings, dates, and empty state
- [x] `workforce/templates/workforce/shifts.html` — edit modal resets stale state, prefills model times, and offers confirmed delete; shift actions now validate overlaps and return accurate errors

## forms (4 templates)

- [x] `forms/templates/forms/edit-field.html` — fixed parent/category bindings and boolean checkbox state, made loaded field IDs unique, and connected labels
- [x] `forms/templates/forms/form.html` — field preview renders active fields; parent binding, cancel controls, unique dialog IDs, and POST-only status actions are covered
- [~] `forms/templates/forms/forms.html` — fixed the page title and create-dialog labels, added an empty state and required fields, and wired the existing edit control to update form metadata; create dialog checked on mobile and desktop, and metadata update/list have regression tests
- [x] `forms/templates/forms/qa-form.html` — fixed the HTML endpoint’s model/dictionary mismatch, rendered correct field types, and added labelled inputs and empty state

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
- [x] `reports/templates/reports/metric-report.html` — added data-backed metric results, date filter, keyboard-scrollable tables, and a narrow-screen empty state
- [ ] `reports/templates/reports/stats-calls.html`
- [ ] `reports/templates/reports/survey.html`
- [ ] `reports/templates/reports/user-activity.html`
- [~] `reports/templates/reports/user-stats.html`
- [~] `reports/templates/reports/waitime.html`
- [ ] `reports/templates/reports/weekday-statistics.html`
