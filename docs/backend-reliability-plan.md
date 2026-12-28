# Holla Backend Reliability Plan

Make the backend secure and reliable across local development and the documented deployment setup, while preserving Holla workflows and existing client behavior. Completion means every known issue has a tested fix or a clearly recorded external dependency; it does not mean claiming unavailable integrations were verified.

## In scope

- Audit and repair backend behavior across Django views, APIs, websocket consumers, forms, models, tasks, migrations, and configuration.
- Support SQLite and PostgreSQL, preserving the current `USE_TZ=False` convention and the documented Africa/Nairobi default unless a deployment owner approves a change.
- Fix known security defects, 500 responses, route and serializer mismatches, setup failures, and missing-record behavior.
- Validate local workflows and staging integrations when their services, credentials, and safe test data are available.
- Keep a finding ledger with evidence, severity, owner or dependency, change, and verification result.

## Findings from repository review

- `docs/system-audit-report.md` records 174 URL patterns and an exploratory sweep of 91 non-parameter paths with 27 HTTP 500 responses. Parameterized paths still need valid-ID and valid-payload tests; the exploratory count is not a confirmed complete failure count.
- The project has two manuals. The Technical Manual describes PostgreSQL, Django, Nginx/Gunicorn, and Asterisk 18 deployment, but does not document API request and response contracts. The User Manual is operational guidance.
- `main/conf/extensions.conf` and `main/conf/extsample.conf` contain real in-repository Asterisk HTTP calls for call creation, status updates, and IVR flow. These files provide a provisional compatibility baseline. No OpenAPI/Swagger spec, Postman collection, or external API consumer is present in the repository.
- The user has separate client documents but does not have them ready. External Asterisk, SMTP, SMS, and ticket service access is not configured locally. Preserve current wire formats where possible and label external compatibility unverified until those materials or staging clients are available.
- Current local evidence: 16 targeted tests pass. `check --deploy` fails with `async.E001` due to a process-wide async-safety override and warns about HTTPS, HSTS, secure cookies, and `DEBUG`.
- `users/fixtures/roles.json` describes Administrator (1), Agent (2), Supervisor (3), and Second Supervisor (4), but repeats the Agent row with primary key 2. Validate and clean the seed path without changing those IDs or meanings.

## Settled requirements and boundaries

- Support both SQLite and PostgreSQL.
- Keep the current timezone convention and preserve report metric definitions.
- Preserve existing client URLs, methods, fields, and response formats where they can be derived from the code. Document each inferred contract and test it.
- Functional ticket PDF export is in scope; PDF visual/template redesign is out of scope.
- Changes to API authentication, role permissions, or any undocumented external behavior must be tested against the in-repository Asterisk calls and held from production use until the available client documents or staging service confirms compatibility.

## Deferred

- **OTP policy:** undecided. Audit the existing login and OTP code, but do not require OTP or configure a delivery path until the deployment owner confirms the policy and supplies an approved delivery and recovery service.
- **External integration proof:** staging checks remain blocked for each service without credentials and a safe test target. Local mocks can verify Holla’s code paths, but do not prove real delivery or Asterisk interoperability.

## Implementation plan

1. **Build a reliable baseline.** Reconcile URL patterns with views and templates; map methods, authentication, inputs, outputs, and state changes. Replace the exploratory sweep with route tests using valid fixtures and explicit invalid-ID cases. Make the test suite discover all apps and establish repeatable SQLite and PostgreSQL test runs.
   - **Done when:** every route family has an owner and test plan; the current known failures reproduce deterministically; the same app tests run against both databases.

2. **Close security and data-handling risks.** Replace shell-built file operations in call audio handling with validated path operations; check all file and CDR path construction. Remove the global async safety override and repair any affected async/ORM boundaries. Review anonymous telephony data APIs and agree on the safest compatible access path using the Asterisk dialplan as a baseline. Keep deploy-only HTTPS and secure-cookie settings environment-specific.
   - **Done when:** injection and access-control tests cover the affected paths; async checks pass without the global override; local settings remain usable and deploy checks no longer flag code defects. Deployment warnings that need real proxy/domain settings remain separately documented.

3. **Repair database portability and reports.** Fix location queries, timezone range handling, and PostgreSQL-only SQL so supported workflows behave on SQLite and PostgreSQL. Define expected values for wallboard and reports before changing query implementations; verify dates around midnight and daylight/timezone boundaries under the existing convention.
   - **Done when:** locations, filtered calls/cases, wallboards, and report endpoints return expected rows and metrics on both databases, with tests for empty, boundary, and representative data.

4. **Repair route and workflow failures.** Correct case and telephony URL/view signatures, serializer field names, missing-record paths, audio and queue edge cases, ticket PDF generation, source/workforce methods, and other confirmed 500s. Keep valid form, call, ticket, and source behaviors stable. Add authorization checks where the current user and role rules make them explicit.
   - **Done when:** each affected workflow has tests for success, invalid input, missing records, unsupported methods, and permission denial where applicable; no affected route returns an unhandled 500.

5. **Make roles and fresh setup deterministic.** Fix the custom user manager’s `extra_fields` behavior and provide a safe repeatable role seed/migration using the documented four IDs and names. Repair role list/detail/edit wiring and dead controls only within the permission rules already present in the application; document any permission decision that cannot be derived from code.
   - **Done when:** a clean database can migrate and create a superuser, role fixtures load without duplicate-key errors, and role/user workflows pass on both databases without changing existing role IDs.

6. **Finish messaging, realtime, and integration paths.** Define the SMS websocket room identity and authentication boundary from the existing source UI and account model; test connect, send, receive, disconnect, and cross-user isolation. Audit OTP without enabling it. Exercise Asterisk and remote ticket/email/SMS paths against staging only when service access and safe test targets are supplied.
   - **Done when:** local websocket workflows are deterministic and isolated; available staging integrations pass end-to-end; unavailable services are listed as blocked with the exact missing dependency.

7. **Run the final regression pass.** Run the complete discovered tests, both database configurations, Django checks, deploy checks, route smoke tests, and targeted security tests. Retest all fixed audit findings and scan for remaining unhandled exceptions. Review migrations on fresh and existing test databases and check logs for errors.
   - **Done when:** every finding is fixed and verified or explicitly blocked with evidence; no unexplained regression or failing test remains; no external integration is called production-ready without staging evidence.

## Acceptance evidence

- A complete route and workflow matrix tied to test cases, including all 174 patterns or a documented reason a pattern is infrastructure-only.
- Passing tests on SQLite and PostgreSQL for the supported route and model behavior.
- Passing `manage.py check`; deploy checks free of code-level failures, with environment-dependent warnings listed.
- Security coverage for shell/path handling, access controls, malformed requests, and websocket isolation.
- Before/after test results for each finding in `docs/system-audit-report.md`, with external checks clearly marked as verified or blocked.
