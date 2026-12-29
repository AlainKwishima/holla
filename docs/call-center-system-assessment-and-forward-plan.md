# Call Center System Assessment and Forward Plan

## Purpose

This report explains the condition of the Holla call center system before the improvement work began, what the project research and technical review found, what has been corrected, and how the work should move forward. It is written for readers who do not work in software development.

## Executive summary

Holla was an established call center application with useful operational features, including call handling, cases, messaging sources, reports, ticketing, workforce scheduling, and user management. It was not a new system built from scratch. The project inherited a system whose screens, server-side rules, database behavior, setup process, and external service connections had grown over time and did not always work together reliably.

The review found three broad concerns:

1. **Reliability:** some common pages, reports, forms, and actions could fail or behave differently depending on the data or database in use.
2. **Security and operational readiness:** selected API and file-handling paths needed stronger controls, and some deployment or external service assumptions could not be confirmed from the local project alone.
3. **Usability and consistency:** the interface needed a shared visual foundation, clearer navigation and form behavior, better accessibility, and more reliable small-screen layouts.

The work addressed many confirmed defects, added automated coverage around repaired behavior, and documented the limits of local verification. Live Asterisk, email, SMS, and ticket integrations, along with production-specific security settings, still require checks in the appropriate staging or deployment environment.

## What the system looked like before the work

The starting system was a Django-based call center application connected by design to telephony and other services. It had many screens and workflows, but the repository did not include a complete API contract for external clients. The technical manual described a deployment involving PostgreSQL, Django, Nginx/Gunicorn, and Asterisk; local development could use SQLite. This meant the team had to investigate both the code and the documented operational setup to understand expected behavior.

The inherited concerns were not all visible from one screen. Some appeared only when a route received a particular method, when a record was missing, when a user had a certain role, or when an application ran against a different database. A visual review also found incomplete coverage: the early checklist covered representative routes, while a full rendered review of every screen and mobile state was still unfinished.

## What our research found

The findings below are grouped by the effect they could have on staff, supervisors, and system operators.

### A. Workflows could break or return confusing results

The code review found mismatches between some pages, routes, submitted fields, and server actions. Examples included a case detail route connected to the wrong kind of view, a telephony serializer field-name mismatch, and role detail/edit routes or controls that did not work consistently.

Other examples affected real tasks:

- A calendar form could submit a date range to fields that expected start and end times.
- Dynamic form relationship choices could be submitted but not reliably saved.
- Ticket PDF export used an implementation intended for a list, although the action concerned one ticket.
- Some source-contact and calendar routes did not handle unsupported request methods cleanly.
- Missing audio, form, survey, or comment records could lead to server errors or inconsistent responses.
- A text message screen selected the wrong template in one confirmed path.

**Why it mattered:** users could be blocked from completing a task, see incorrect or incomplete information, or encounter an error that gave them no clear next step.

### B. Access controls and handling of call data needed review

Several server paths warranted stronger protection or safer handling:

- A request to an endpoint-provisioning route could attempt work even when sent anonymously and with the wrong request method.
- Reviewed telephony configuration APIs exposed information without the intended authentication boundary.
- A call recording copy operation assembled a system command from call-record data, which could make unexpected data unsafe to process.
- The SMS websocket did not establish an authenticated, per-user boundary for live message rooms.
- A case-report API had no explicit access rule in the code reviewed. The audit recorded this as an open concern because its external client expectations were not available.
- A process-wide async-safety override contributed to a Django deployment-check failure.

**Why it mattered:** these paths could permit unintended access or changes, mishandle file paths, mix live messages between users, or make system checks less trustworthy.

### C. The same feature could behave differently across databases

Some location, source-inbox, wallboard, and report queries depended on PostgreSQL-specific behavior. Local development used SQLite, so local results did not necessarily predict behavior in the documented PostgreSQL deployment. Date filtering also mixed timezone-aware values with a project configuration that used non-timezone-aware datetimes.

**Why it mattered:** a feature could appear healthy in one environment and fail, omit records, or report different results in another, especially around date boundaries.

### D. New installations and data defaults were not fully dependable

Several apps lacked migrations needed for repeatable database setup. The role seed data contained a duplicate entry, and the custom user manager did not reliably retain all supplied fields. Some generated values were calculated too early and could be reused rather than generated for each new record.

**Why it mattered:** fresh setup could be error-prone, and existing installations needed care when adopting new migrations so that established data was not overwritten or misinterpreted.

### E. Reporting and wallboard behavior needed more dependable definitions

The review found database-specific report calculations, a legacy case report route that no longer matched the current model, and report states that needed clearer handling when there was no matching data. The project also needed to distinguish measured values from proxy calculations when the underlying records did not capture the full business definition.

**Why it mattered:** managers could see an unavailable report, a server error, or a number that appeared more definitive than the data justified.

### F. The user interface needed a consistent and accessible foundation

The interface had grown from older Bootstrap-era screens, and the system did not yet apply one consistent design across all workflows. The review recorded navigation highlighting problems, accessibility gaps in labels and focus states, dialogs and forms needing clearer behavior, and messaging layouts that could be cramped on short or narrow screens.

The design work also had an explicit coverage limit: connecting shared styles to a template did not mean that every route had been visually inspected at every screen size. The checklists tracked this distinction.

**Why it mattered:** staff had to spend more effort locating actions and interpreting screens, while keyboard users and people working from smaller devices could have difficulty completing tasks.

## What was changed in response

### Reliability and data handling

- Corrected reviewed route, view, serializer, form, and export mismatches.
- Added explicit handling for missing records, malformed inputs, unsupported methods, invalid queue states, and absent telephony configuration.
- Replaced shell-built recording copy behavior with validated path checks and a Python file-copy operation.
- Made reviewed report, wallboard, location, and inbox queries portable across SQLite and PostgreSQL.
- Standardized audited date-range handling while preserving the application’s existing timezone convention.
- Added migrations and corrected role seeding, user creation, and generated model defaults.

### Access boundaries

- Made endpoint provisioning an administrator-only, CSRF-protected POST operation, with repeatable behavior.
- Required authenticated access for reviewed telephony configuration APIs.
- Added authenticated SMS websocket handling and per-user room isolation.
- Removed the global async-safety override and repaired the affected wallboard data path.
- Kept some external-facing behavior gated for staging review where changing it could affect an Asterisk or other client.

### Interface and workflow improvements

- Added shared semantic colors, typography, spacing, focus states, and light/dark theme behavior.
- Corrected selected navigation active states and refined responsive navigation and messaging layouts.
- Improved form labels, dialog controls, empty states, and accessibility behavior in reviewed screens.
- Connected report catalog entries to data-backed reports and improved report date filtering and empty results.
- Preserved the Django template frontend and existing Bootstrap-dependent widgets while applying the shared styles incrementally.

## Evidence recorded during the work

The project notes report the following at their respective checkpoints:

- The UI and workflow test suite reached 106 passing Django tests.
- A backend reliability pass recorded 52 passing tests on SQLite and 52 on PostgreSQL for its repaired findings.
- Django system checks and the Tailwind CSS build passed at recorded checkpoints.
- A smoke sweep exercised 147 simple URL paths with placeholder values and found no server-side 5xx responses. This was a route smoke check, not full proof of every workflow with valid business data.
- Representative screens were reviewed in light and dark themes and at desktop and mobile dimensions. Specific follow-up checks covered messaging on short screens and report empty states.

The project records are [the backend reliability plan](./backend-reliability-plan.md), [the backend audit](./backend-audit.md), [the system audit report](./system-audit-report.md), [the UI migration checklist](./ui-migration-checklist.md), and [the UI overhaul checklist](./ui-overhaul-checklist.md). Counts and status statements in these files refer to different checkpoints and scopes, so they should not be combined into one claim of complete system coverage.

## Detailed backend finding register

The backend audit assigned each specific problem an ID. The following register translates those findings into management language and records the documented response. “Fixed” means the code change and the listed local checks are recorded; it does not automatically mean a live external integration has been verified.

### A-01 — Telephony provisioning could be triggered by an anonymous GET

**What was wrong:** A normal web read request to `/endpoints/` attempted telephony provisioning. GET is generally expected to display or retrieve information; provisioning changes system state.

**Why it mattered:** An unauthenticated visitor should not be able to initiate a configuration-changing operation just by requesting a page or URL. It could also trigger duplicate or unintended setup work.

**Response:** Provisioning was changed to an administrator-only POST protected against cross-site request forgery (CSRF). The operation was made atomic and idempotent, meaning a repeated approved request should not create duplicate work.

**Evidence and remaining requirement:** The audit records GET as returning 405 Method Not Allowed and five provisioning tests passing. Existing local endpoint rows 1026–1098 were deliberately not altered because there was no pre-audit backup to establish their origin. Confirm the configured Asterisk client can use the protected operation before a production rollout.

### A-02 — Call recording copy used a command assembled from data

**What was wrong:** The recording-copy path built a shell command using values from call detail records (CDRs).

**Why it mattered:** Shell commands interpret special characters. If a value is malformed or hostile, a command can do more than copy the intended file. Even without an attack, bad paths can copy the wrong file or fail unpredictably.

**Response:** The code now validates that the requested source is inside the allowed recording directory and copies it with Python file operations instead of constructing a shell command.

**Evidence and remaining requirement:** Normal copy and path-traversal rejection tests pass. The audit recommends checking other file and CDR path construction as part of the security review.

### A-03 — Telephony configuration APIs exposed data without authentication

**What was wrong:** AOR, authentication, and endpoint configuration APIs could return telephony configuration to anonymous callers.

**Why it mattered:** These settings can disclose operational details and could be depended on by a telephony client. Restricting them improves access control, but changes can also break older clients if their authentication contract is not updated.

**Response:** Token or session authentication is now required on the reviewed APIs, with tests around access.

**Evidence and remaining requirement:** Local API tests pass. Deployment is gated on confirming the legacy Asterisk/configuration client’s authentication and response expectations in staging. The repository has dialplan examples, but no complete external API specification or consumer implementation.

### A-04 — Location and inbox queries relied on PostgreSQL-only behavior

**What was wrong:** Some location and source inbox queries used `distinct(field)`, a database behavior not supported in the same way by SQLite.

**Why it mattered:** Developers could run the application locally and see a failure that differed from the PostgreSQL deployment, or the reverse. The location and latest-message lists could be incomplete or unavailable.

**Response:** The queries were rewritten to use portable grouping and deterministic latest-message selection.

**Evidence and remaining requirement:** Location, SMS, and WhatsApp tests are recorded as passing. Keep both SQLite and PostgreSQL in the ongoing validation matrix.

### A-05 — Date filters mixed incompatible timezone formats

**What was wrong:** Some filters combined timezone-aware date boundaries with a project configuration using `USE_TZ=False`.

**Why it mattered:** Calls or cases near midnight could be omitted, placed on the wrong day, or cause an error. Date-based reports are especially sensitive to this.

**Response:** The audited call, case, API, and report filters use shared Africa/Nairobi local date-range helpers that match the existing application convention. The global timezone convention was not changed.

**Evidence and remaining requirement:** Date-boundary tests are recorded. Staging should still compare representative dates and business expectations, particularly around midnight and daylight/timezone transitions relevant to deployments.

### A-06 — Wallboard and report calculations depended on database-specific SQL

**What was wrong:** Some live report and wallboard paths depended on PostgreSQL-specific casts, JSON operations, or string SQL.

**Why it mattered:** Queries might fail on SQLite or return results differently across databases, making operational dashboards and performance reports unreliable.

**Response:** Audited metrics and IVR language parsing were moved to portable ORM queries or Python processing. Wallboard data paths were also made portable.

**Evidence and remaining requirement:** Report and wallboard request tests passed on SQLite and PostgreSQL in the backend pass. The current report definitions still need business-owner confirmation where the model does not hold the underlying event detail.

### A-07 — Role detail and editing workflows were broken

**What was wrong:** Role list, detail, and edit routes or controls did not consistently connect to working views.

**Why it mattered:** Administrators could have difficulty inspecting or changing the access roles used to control staff capabilities.

**Response:** Role list, detail, create, and edit paths were repaired. Creation and editing are administrator-only under the existing permission model.

**Evidence and remaining requirement:** Role workflow tests are recorded. Role deletion was not added because the code did not define a safe policy for what should happen to users assigned to a deleted role.

### A-08 — Case detail route and telephony serializer field did not match

**What was wrong:** The case detail URL pointed to the wrong kind of handler, and an AOR serializer field name differed from the expected legacy API field.

**Why it mattered:** Users or connected systems could be unable to retrieve a case or could receive an API response that no longer matched what the client expected.

**Response:** The case route now uses an authenticated retrieve view. The serializer preserves the legacy `maxcontacts` response name.

**Evidence and remaining requirement:** API tests pass locally. External clients still need contract checks where the repository cannot establish their usage.

### A-09 — SMS websocket lacked authenticated per-user isolation

**What was wrong:** The websocket did not establish a verified authenticated user identity and per-user message room boundary.

**Why it mattered:** Realtime messaging must not deliver one user’s private messages into another user’s session.

**Response:** Authentication middleware, unauthenticated connection rejection, per-user group isolation, and malformed-payload handling were added.

**Evidence and remaining requirement:** Local tests cover authentication, isolation, and malformed data. No active in-repository producer or browser caller was found, so successful live message delivery remains unverified until the actual SMS integration is exercised.

### A-10 — Ticket PDF export used the wrong view shape

**What was wrong:** The PDF export was implemented like a list view while the workflow needed to render one selected ticket.

**Why it mattered:** Staff could fail to produce a PDF for an individual ticket, a task that may support customer or internal follow-up.

**Response:** Export now returns an authenticated single-ticket PDF response and handles a missing ticket with 404 Not Found.

**Evidence and remaining requirement:** Ticket PDF tests passed when the documented Homebrew native-library path needed by WeasyPrint was present. The external ticket service is separate from local PDF rendering.

### A-11 — Missing call audio and invalid queue requests could become server errors

**What was wrong:** Missing CDR/audio data and unconfigured queue or endpoint states could reach code paths that raised server errors. Some call-control mutations also needed to reject unsafe request methods.

**Why it mattered:** A missing recording should result in a clear unavailable response, not a broken server page. Queue, transfer, and conference operations change call state and should not be triggered by a read-only GET.

**Response:** Missing recording/CDR requests return 404; invalid queue status returns 400; absent endpoint/queue conditions return 409 Conflict. Queue, transfer, and conference mutations require POST.

**Evidence and remaining requirement:** Tests cover missing records, invalid status, absent configuration, and unsupported GET. Real AMI and telephony behavior needs staging validation.

### A-12 — Dynamic form relationship IDs did not reliably persist

**What was wrong:** IDs selected for parent or related form fields were not consistently parsed and saved.

**Why it mattered:** Form builders could appear to accept a relationship but later show the wrong structure or lose the relationship.

**Response:** Submitted IDs are parsed, checked against the same form, and saved only when valid. Empty, invalid, and valid relationship cases are covered.

**Evidence and remaining requirement:** Regression tests are recorded as passing; continue verifying with representative real form structures.

### A-13 — Unsupported source-contact and calendar methods could fail unclearly

**What was wrong:** Some source contact and calendar-event endpoints did not return a clear response for methods they did not support.

**Why it mattered:** Browser or integration mistakes should receive a clear method error rather than an internal error that looks like an outage.

**Response:** Explicit method responses were added, while valid POST behavior remains supported.

**Evidence and remaining requirement:** Tests cover valid POST and unsupported methods. The workforce event API also now requires session or token authentication and records the authenticated creator.

### A-14 — Missing form, survey, and comment records had inconsistent outcomes

**What was wrong:** Missing records could be handled differently across rendered page and JSON routes, including paths that did not produce a clean not-found response.

**Why it mattered:** Users and connected clients need a predictable response when an item has been removed or an ID is invalid.

**Response:** Form pages render a 404 page; survey and comment JSON endpoints return 404 responses.

**Evidence and remaining requirement:** Confirmed missing-record routes have tests. The full parameterized-route inventory still needs valid and invalid record coverage.

### A-15 — External integrations were not provable in the local environment

**What was wrong:** Staging access, credentials, and safe test targets were unavailable for Asterisk/AMI, SMTP, SMS, and ticket delivery.

**Why it mattered:** A local mock or test can show that Holla makes an expected request, but cannot prove that a real provider accepts it, delivers a message, or follows the expected protocol.

**Response:** These areas were marked blocked rather than counted as passed. Local tests validate code paths only.

**Required next step:** Obtain staging host and credentials, a safe test phone/recipient/ticket, and client documentation. Run and record controlled end-to-end checks.

### A-16 — SMS route selected the wrong template

**What was wrong:** A reviewed SMS route rendered an incorrect template.

**Why it mattered:** Staff could see the wrong screen or controls for the selected communication channel.

**Response:** The route now uses the SMS template.

**Evidence and remaining requirement:** A local regression test passes. Live SMS transport remains separately unverified under A-15.

### A-17 — OTP sign-in policy and delivery were unsettled

**What was wrong:** OTP code existed, but whether it should be required and how codes should be delivered and recovered had not been decided.

**Why it mattered:** Requiring OTP without a reliable delivery and recovery service can lock out legitimate staff; leaving it optional has different security implications.

**Response:** OTP remained optional and unwired. No sign-in requirement or delivery path was enabled by assumption.

**Required next step:** The deployment/product owner must decide policy, approved delivery channel, recovery process, and operational support before activation.

### A-18 — Global async-safety override caused a deploy-check failure

**What was wrong:** A process-wide override weakened Django’s async safety guard and caused a deployment system check error.

**Why it mattered:** A guard exists to prevent unsafe database operations across async boundaries. Disabling it globally can hide real defects.

**Response:** The override was removed and the ORM-backed wallboard path was made synchronous where required.

**Evidence and remaining requirement:** The code-level async error was cleared. Remaining `check --deploy` warnings depend on real domain and proxy settings.

### A-19 — Fresh user setup and role seeding were unreliable

**What was wrong:** The role fixture duplicated the Agent row, and the custom user manager dropped extra fields. Fresh installs could lack a dependable canonical role setup.

**Why it mattered:** A new installation might fail to seed roles correctly or create users with incomplete attributes, affecting access and administrator setup.

**Response:** The duplicate fixture entry was removed; a migration seeds the four documented role IDs/names; the manager and superuser creation behavior were corrected.

**Evidence and remaining requirement:** Manager and superuser tests pass. Existing production role IDs and data must be checked before migration adoption.

### A-20 — First-login interval helper assumed a record existed

**What was wrong:** A first-login log interval helper indexed a row that might not exist and was not correctly scoped to the user.

**Why it mattered:** A first login or incomplete history could produce an exception instead of starting a clean interval.

**Response:** The helper now guards missing rows and uses user-scoped data.

**Evidence and remaining requirement:** A regression test passes; retain this as a first-login and missing-history case in future testing.

### A-21 — Shared modal controls had hard-coded dark-mode colors

**What was wrong:** Some shared modal control colors did not follow semantic theme values.

**Why it mattered:** Controls could become difficult to see or inconsistent when users switched to dark mode.

**Response/status:** The backend reliability audit did not include this in its repair scope. It was assigned to the UI workstream for visual review and correction.

**Required next step:** Complete a full modal and shared-control review in both themes, including keyboard focus and contrast.

### A-22 — Calendar form sent a date range to time fields

**What was wrong:** The calendar event form submitted a date range directly to fields expecting actual event start and end times.

**Why it mattered:** Events could fail to save or be saved with the wrong time values.

**Response:** The form and endpoint now map valid calendar date/time fields to the model and reject malformed input.

**Evidence and remaining requirement:** Tests cover valid creation and malformed input; authenticated event creation is covered separately in the backend audit.

### A-23 — Optional dynamic fields could store null in required text columns

**What was wrong:** Missing optional values could be stored as database nulls in text columns that were defined as non-null.

**Why it mattered:** Saving an otherwise valid form could fail due to a mismatch between optional UI input and database requirements.

**Response:** Missing optional values are normalized to empty strings.

**Evidence and remaining requirement:** The optional-value regression test passes; continue checking field-type combinations in form creation and preview.

### A-24 — Custom 404 handler passed the wrong context shape

**What was wrong:** The custom missing-form handler passed an exception object in a context format the template did not expect.

**Why it mattered:** The error page itself could fail while trying to explain that the requested form was missing.

**Response:** The handler now renders a valid 404 response with the expected context.

**Evidence and remaining requirement:** The missing-form route is tested as a rendered 404.

## Detailed interface and workflow research

The UI review was broader than a color change. It treated a staff screen as a complete task: find the correct area, understand the state, enter or inspect information, submit the action, and recover from errors. The report below summarizes the workstreams documented in the UI checklists.

### Shared navigation and application shell

- Sidebar active-state matching was corrected to use exact named routes and route parameters, so sections such as dashboard, sources, cases, reports, and settings highlight the appropriate item.
- Shared navigation and responsive behavior were refined, including a mobile drawer. Recorded checks say the drawer opens, Escape closes it, and focus returns to the toggle control.
- Shared colors and status meanings were kept semantic: a status should retain the same meaning in light and dark themes, and the status should not depend on color alone.
- Keyboard focus styling and browser zoom were retained so users can see where keyboard input will go and enlarge the page.

### Messaging and source screens

- The source chat pane had been positioned off-screen in one reviewed state; it was corrected.
- WhatsApp composer placement could conflict with the page footer on short mobile screens. CSS behavior was adjusted and checked at 390×844, 756×469, 680×600, and 1440×900, with the composer visible and no horizontal overflow recorded at those sizes.
- SMS and WhatsApp templates and route behavior were reviewed, and the SMS wrong-template issue was corrected.
- Telegram had no template in the earlier checkout; a reference-list template was added. This displays existing reference data; it does not add or verify Telegram ingestion.
- Email and Twitter source screens could log failures because their local external feed/service configuration was unavailable. Their page response alone is not evidence of successful live feed ingestion.

### Users, roles, settings, and accessibility

- User-management actions were repaired and made more explicit; disabled users remain visible so administrators can re-enable them.
- Account administrator status follows the selected Administrator role instead of being forced on for every account.
- Role names reject case-insensitive duplicates. Direct user-management writes require administrator access.
- Profile forms, dialog labels, icon controls, and telephony settings labels were refined for accessibility and clarity.
- Remaining modal dark-theme colors were explicitly listed as needing visual review rather than being treated as a completed backend fix.

### Forms and QA flows

- Parent/category bindings and boolean checkbox state were corrected in dynamic field editing.
- Relationship IDs are checked against the same form; previews use active fields; status changes use POST; and dialogs avoid duplicate IDs.
- The QA HTML endpoint was repaired to match the model data and render the correct field types.
- Missing QA configuration now has a clear setup state instead of an ambiguous or broken screen.

### Tickets, cases, calls, and reports

- Ticket create and detail screens were connected to working forms and shared layouts; single-ticket PDF behavior was repaired separately.
- Case and call paths were reviewed for route matching, missing data, date range handling, and queue state.
- Report catalog entries were made data-backed. Legacy daily/hourly/weekday/CDR routes render through the revised report template.
- The report date picker was corrected to load installed local Moment and daterangepicker assets. Recorded browser checks returned 200 for those resources and confirmed initialization.
- Report results use a scrollable table region on narrow screens while empty-state text stays visible outside the horizontally scrolling table.
- Some business metrics are necessarily proxies because the database does not store every real-world event. First-call resolution is documented as completed cases with one linked CDR divided by completed cases with at least one linked CDR. IVR rate uses the IVR disposition in the CDR model; gateway-specific disconnect reasons are not stored.

### Workforce and calendar

- The calendar now loads saved API events instead of relying on hard-coded demo data and provides empty/error handling.
- Shift creation and editing validate time order and overlap; deletion requires confirmation; failed off-day saves restore the checkbox state.
- Schedule and off-day pages handle historical values safely and expose empty states.
- Calendar events are created with authenticated users recorded as their creator.

### Coverage boundaries for the interface

The UI overhaul checklist lists 114 HTML templates, including shared partials and email templates; that is not 114 unique screens. Email and PDF/print template visual redesign were out of scope, though PDF functionality was audited. A checked template means shared foundation styles were wired in, not necessarily that every screen had a final screenshot review. The UI migration checklist states the full in-app migration and visual review remain in progress at its recorded checkpoint.

## Requirements for the next phase

### Required inputs from system and service owners

1. **Staging access:** base URLs/hosts, credentials, network access, and maintenance windows for Asterisk/AMI, ticket service, mail, SMS, and any gateway.
2. **Safe test targets:** a test extension, phone number, email recipient, ticket/project, and representative records that may be created or changed without affecting customers.
3. **External API/client contracts:** documentation or a working client for calls, IVR, endpoint provisioning, cases, and any report consumers. Where documentation does not exist, the owner must approve observed behavior as the contract.
4. **Deployment topology:** production domain, TLS termination point, reverse-proxy header behavior, allowed hosts, and approved HSTS/subdomain policy.
5. **Data migration plan:** current production schema/version, role IDs and assignments, backup and restore owner, maintenance window, and rollback procedure.
6. **Product/security decisions:** OTP requirement and delivery/recovery policy; approved authentication for each public integration; role deletion and role-change policy; definitions and acceptance thresholds for business reports.

### Required route and workflow test record

For each user-facing workflow and API family, record:

- Intended user and required role or authentication.
- URL and permitted HTTP method(s).
- Required fields and accepted value formats.
- Expected success response and resulting data change.
- Missing-record, invalid-value, duplicate-submit, and unsupported-method behavior.
- Database coverage on SQLite and PostgreSQL where applicable.
- External dependency and whether the check ran against a mock or the real staging service.
- Evidence, date, result, defect reference, and retest status.

Do not count placeholder-parameter route sweeps as valid business-flow tests. Keep a separate route inventory for regex/DRF variants, websocket paths, and infrastructure routes.

### Deployment and migration readiness gates

Before production deployment:

- Confirm all required database migrations on a copy of the production schema and data.
- Take and verify an operator-managed backup and rehearse restore or rollback steps.
- Confirm external client compatibility for every changed authentication or request/response contract.
- Set production `DEBUG=False`, allowed hosts, HTTPS behavior, secure session and CSRF cookies, and HSTS based on the real ingress and domain.
- Verify no secrets or message/token payloads are exposed in logs.
- Run the approved staging smoke plan and record pass/fail evidence for call control, messaging, ticketing, reports, and user access.
- Name an owner for each blocked integration and the exact condition that will unblock it.

### Suggested sequence and completion criteria

| Phase | Work | Completion evidence |
|---|---|---|
| 1. Baseline and ownership | Complete route/workflow inventory; assign owner; capture existing external contracts and business definitions. | Approved matrix covers all user-facing routes and integrations, with infrastructure-only exclusions documented. |
| 2. Local regression | Run the discovered suite, checks, template compilation, JavaScript checks, and supported database tests; close regressions from current changes. | Reproducible commands and dated results; no unexplained failures. |
| 3. Staging integration | Exercise real calls, SMS, email, ticket sync, API authentication, and websocket delivery using safe targets. | Each integration has end-to-end evidence or a named blocker with required access listed. |
| 4. Production configuration and migration | Verify deployment security values and migration adoption against production-like schema/data. | Approved configuration record, backup/restore evidence, and migration/rollback runbook. |
| 5. UI/accessibility completion | Finish the screen-by-screen review for responsive layouts, themes, keyboard access, focus, labels, and error/empty/success states. | Screen matrix records pass/fail/blocked per viewport and theme; findings have owner and retest evidence. |
| 6. Release decision | Review remaining critical/high issues, blocked integrations, and business metric definitions with owners. | Explicit go/no-go record; no claim of production readiness where required evidence is absent. |

## Evidence interpretation and caveats

- The initial exploratory route sweep recorded **27 errors among 91 non-parameterized paths**. The plan explicitly says this was exploratory, not a valid-input route test and not a confirmed full failure count.
- A later authenticated smoke sweep exercised **147 simple paths** by substituting placeholder values. It recorded 122 HTTP 200, 12 HTTP 405, 11 HTTP 404, 2 HTTP 302, and zero 5xx. Expected 404/405/302 responses are not failures by themselves. This sweep does not cover every valid workflow, all URL patterns, or all regex/DRF variants.
- One backend audit checkpoint recorded no PostgreSQL service or credentials available for its full run, while a later reliability report records 52 SQLite and 52 temporary PostgreSQL test passes. These statements describe different checkpoints; the later temporary database evidence should not be retroactively attributed to the earlier checkpoint.
- A local test can establish Holla’s handling of mocked requests, but cannot prove service delivery, Asterisk compatibility, production latency, or access policy in the live environment.
- Local `check --deploy` warnings for DEBUG, HTTPS redirect, secure cookies, and HSTS are configuration-dependent. They must be assessed against the real domain and TLS/proxy setup rather than treated as proof that production is insecure or secure.
- Migration files added for previously unmigrated apps need careful adoption on databases that already contain tables. Verify schema equivalence before using Django’s fake-initial procedure; do not blindly apply initial migrations to populated production data.
- OTP remains deferred. The project did not decide the authentication policy, code delivery path, or recovery process.

## Forward plan

### 1. Complete the route and workflow coverage map

Map every current screen, API, websocket, and user action to its expected inputs, access rules, result, and test. Use realistic valid records as well as missing-record and invalid-input cases. Keep infrastructure-only routes clearly separated from staff-facing screens.

**Outcome:** the team can show which workflows have been exercised and which remain untested.

### 2. Confirm external integrations in staging

Use safe staging targets and the actual client configuration to verify Asterisk call control, telephony API compatibility, email, SMS, websocket delivery, and ticket-service behavior. Confirm request methods, authentication, field names, and response formats before changing any remaining external contract.

**Outcome:** local code tests are complemented by evidence that the real connected services work together.

### 3. Set production security values with the deployment owner

Configure and verify the real domain, HTTPS and reverse-proxy behavior, secure session and CSRF cookies, HSTS policy, allowed hosts, and debug setting. These depend on the production network and domain, so source code alone cannot establish the right values.

**Outcome:** deployment checks are based on the actual hosting arrangement rather than local development defaults.

### 4. Review database migration adoption before rollout

Compare the current deployed database schema with the new migrations, take an operator-managed backup, and follow the documented adoption process for any app tables that were created before migrations existed.

**Outcome:** improvements can be applied without treating an existing production database like an empty development database.

### 5. Finish the visual and accessibility review

Continue the page-by-page review across desktop and mobile sizes, both themes, keyboard navigation, focus visibility, dialogs, long text, and meaningful loading, empty, error, and success states. Track visual review separately from automated test coverage.

**Outcome:** the team can report clearly which screens were both functionally and visually reviewed.

### 6. Keep OTP and unresolved API policy decisions explicit

OTP remains optional and unwired in the recorded work because the sign-in policy and delivery/recovery service were not settled. The case-report API and other external-facing routes also need owner and client confirmation before their access rules are changed.

**Outcome:** product and security decisions are made with the right owner and integration evidence, rather than inferred from incomplete local documentation.

## Current conclusion

The call center system had accumulated defects across workflows, data access, database portability, initial setup, reporting, and interface consistency. The project researched these issues through source review, route and workflow checks, database tests, and UI inspection. It then corrected many confirmed defects and recorded evidence for those changes.

The next phase should focus on completing the route matrix, validating live integrations and production settings in staging, safely adopting migrations, and finishing visual review. Until those checks are complete, the appropriate claim is that Holla has been materially improved and locally tested, with specific live-environment dependencies still to be verified.
