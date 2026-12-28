# Holla System Audit

Audit the redesigned Django application end to end, record evidence and unresolved risks, and correct verified defects while preserving existing workflows and the approved design system. Validate local behavior and use staging integrations when the required services and credentials are available.

## In scope

- Every in-app URL, page, template, shared component, form, dialog, navigation path, and meaningful loading, empty, error, and success state.
- Core workflows across main, calls, sources, users, ticketing, reports, forms, workforce, wallboards, and relevant API and websocket paths that may be affected by the redesign.
- Visual consistency with the user-provided design-system.md, including light/dark themes, stable status meanings, device preference with manual override, keyboard focus, contrast, responsive layouts, and reduced motion.
- Runtime behavior, form validation, authorization, browser errors, accessibility, usability, and performance indicators.
- Clear, low-risk bug fixes with a stated purpose. Significant design, architecture, or functional changes require user approval before implementation.
- Django templates remain the frontend. Email and PDF/print templates stay outside the visual redesign scope; related business logic and API contracts may still be checked for regressions.

## Decisions

- **Environment:** Test the local development setup and include staging integrations when services and credentials are available. Mark unavailable integrations as blocked or unverified instead of treating them as passed.
- **Change approval:** Fix verified low-risk defects and retest them. Present significant proposed changes with their purpose and impact before implementation.
- **Design and architecture:** Keep the established design-system.md, Django templates, stable status colors, and device-default theme with a manual switch.

## Findings that shape the audit

- The existing UI checklist records 20 representative route checks. It leaves rendered review of every page and mobile breakpoints unfinished.
- Its template inventory has about 109 entries, including six ticket email templates that are out of scope for visual review. The audit must reconcile this inventory against live URL patterns and template usage before setting final coverage counts.
- Local setup uses SQLite and documents external requirements for Asterisk, mail, and remote ticket services. SMS is simulated locally; email OTP can use the console backend. These local paths do not prove delivery or behavior in staging.
- The project currently has no discovered automated test suite and no declared frontend lint or build command. Existing checks need to be run, and gaps need to be recorded rather than inferred as passing.
- Main websocket routes and the `/api/` URL group are part of the regression surface even though this work does not redesign them.

## Audit and correction plan

1. **Build the coverage map.** Reconcile Django URL patterns, templates, shared components, app modules, API endpoints, and websocket routes. Map each in-app screen to its template and user workflow. Mark excluded email and PDF/print surfaces explicitly.
2. **Establish a baseline.** Run Django system checks, existing tests, static JavaScript checks, and any project-supported lint/build commands. Start the local app, inspect server/browser errors, and record dependencies that prevent a workflow from running.
3. **Audit screens and states.** Visit every mapped in-app screen with representative data and empty/error cases where available. Review desktop and mobile layouts, both themes, text zoom, keyboard navigation, focus visibility, dialogs, dense tables, and translated or long text where supported.
4. **Exercise workflows.** Trace sign-in and OTP, navigation, case and ticket actions, forms, reports, workforce, sources/chat, wallboards, and relevant API/websocket behavior. Test local workflows first; test staging integrations only with the configured services and credentials available for that environment.
5. **Log findings before changes.** For each issue, record severity, affected page/workflow, evidence, what is wrong, why it matters, root cause, recommended correction, and functional/regression impact. Group duplicate symptoms under a confirmed root cause.
6. **Correct and retest.** Implement verified low-risk fixes, then repeat the affected workflow and nearby regression checks. Stop at significant design, architecture, or behavior changes and present the recommendation and impact for user approval.
7. **Run the final audit.** Repeat the route and workflow matrix, system checks, available automated checks, desktop/mobile review, and browser error review. Publish the audit report with passed, failed, blocked, and untested items clearly separated.

## Verification evidence

- A complete route/template/component/workflow matrix with coverage status and exclusions.
- Runtime results for each screen and workflow, including desktop/mobile viewport checks and light/dark theme checks.
- Findings with severity, root cause, recommended fix, impact, disposition, and retest evidence.
- Django, test, JavaScript, lint/build, API, websocket, and staging integration results where applicable, with unavailable checks marked clearly.
- A final regression summary and remaining risks; no production-readiness claim where staging services or credentials were unavailable.
