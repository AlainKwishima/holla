# Holla UI Migration to Tailwind

Move Holla’s in-app interface to a consistent Tailwind CSS foundation while keeping Django templates and plain JavaScript. Keep the user-provided design system as the visual source of truth, preserve existing workflows, and review each rendered step before expanding it.

## Decisions

- Keep Django templates and Django’s static file serving.
- Use Tailwind CSS with a CLI build and plain JavaScript. Do not add React or TypeScript.
- Keep existing URLs, form submissions, API contracts, permissions, and business behavior.
- Redesign in-app screens only. Email and PDF/print visuals stay out of scope.
- Keep device-default theme behavior with a manual light/dark switch.
- Keep status meanings and status colors stable in both themes.
- Use the design analysis in [`design-system-analysis.md`](./design-system-analysis.md) as the available implementation reference for the user-provided `design-system.md`.

## Current setup

- Django renders templates in eight app template trees: main (31 files), calls (16), sources (7), ticket (19), users (5), workforce (4), forms (4), and reports (27), for 113 template files total. The number includes shared and partial templates, not 113 unique screens.
- The main shell loads legacy Bootstrap-era CSS and jQuery plugins. The ticket shell loads Bootstrap 5 from a CDN and the shared Holla design CSS.
- `package.json` has vendor libraries but no frontend build scripts. Node 26 and Yarn 1 are available in the workspace.
- The repository does not contain React/TypeScript source or an existing Tailwind pipeline.
- Tailwind’s current CLI builds a CSS file by scanning source files for class names. Its CLI is a separate package. Use explicit Django template sources so generated CSS covers all app templates. See the [Tailwind CLI installation guide](https://tailwindcss.com/docs/installation/tailwind-cli).
- The original `design-system.md` attachment is not present at its former temporary path. Its saved analysis records semantic colors, typography, spacing, shell sizing, theme behavior, stable status semantics, touch targets, focus states, and motion guidance.

## Scope

- Add a repeatable development and production Tailwind build command and check in the generated static CSS required to run the app.
- Translate the design system into semantic CSS tokens and reusable styles for navigation, page layout, cards, buttons, forms, tables, status labels, menus, dialogs, and feedback states.
- Migrate the shared main and ticket shells, then every in-app page and partial, including forms, reports, source inboxes, call center pages, role management, and error/auth screens.
- Preserve JavaScript interactions and integrations. Replace Bootstrap/jQuery UI dependencies only after confirming the affected interaction has a working replacement.
- Verify responsive layouts, device and manual themes, stable status colors, keyboard focus, reduced motion, long labels, and text zoom.

## Implementation plan

1. **Establish a safe baseline.** Record the current rendered shell, list all templates and scripts that depend on Bootstrap or jQuery, map shared page shells, and identify a usable browser/screenshot workflow. Keep the private GitHub `main` snapshot as the rollback point.
2. **Add Tailwind build plumbing.** Pin Tailwind and its CLI in `package.json`/`yarn.lock`; add build and watch scripts; scan all Django template and relevant source directories; write the compiled CSS under `main/static/dist/css/`. Confirm a clean build after deleting generated output.
3. **Implement design tokens.** Define the documented light/dark semantic tokens, stable success/warning/info/destructive colors, typography, spacing, radii, border, shadow, focus, and motion values. Keep manual theme choice and device preference working.
4. **Pilot the shared shell.** Rebuild the top navigation and sidebar, plus one representative page, using the existing Django data and links. Render desktop and mobile views in both themes and check keyboard use and existing menu actions before moving on.
5. **Migrate app templates in groups.** Apply shared primitives first, then main/cases, calls, sources, tickets, users/forms/workforce, and reports. Keep an inventory checklist and verify representative success, empty, loading, validation, and error states in each group.
6. **Retire obsolete front-end styling safely.** Remove Bootstrap CSS/JS or jQuery plugins only when a repository-wide reference search and workflow test show they are no longer required. Keep third-party data and call widgets working.
7. **Run the final regression audit.** Build production CSS, run Django checks/tests and available JavaScript checks, smoke-test routes, and inspect desktop/mobile layouts and both themes. Record pages that could not be rendered or integrations that require staging.

## Completion evidence

- One documented Tailwind build command works from a clean dependency install and produces the static CSS consumed by Django.
- All 113 template files have an explicit disposition: migrated screen/partial, intentionally shared, or out of scope with a reason.
- The main shell and ticket shell use the same tokens and shared components where their existing structure allows it.
- No broken navigation, form, modal, table, call control, or source inbox interaction is introduced.
- Required light/dark, mobile, keyboard-focus, reduced-motion, and stable-status behavior is checked in a rendered browser where available.
- Automated checks pass; any unavailable browser, staging, or external-service verification is listed as blocked rather than claimed complete.

## Work completed so far

- Added Tailwind CSS 4.3.5 and its CLI as pinned Yarn-resolved development dependencies, with `css:build` and `css:watch` commands.
- Added a utility-only entry point that scans all Django template files and first-party JavaScript, maps design-system tokens, and avoids Tailwind preflight while Bootstrap is still in use.
- Generated and linked the CSS bundle from both the main Django shell and ticket shell; both now consume the same font and foreground utilities.
- Started the template migration checklist in [`ui-migration-checklist.md`](./ui-migration-checklist.md). The full page migration and visual QA remain incomplete.
- `yarn css:build` succeeds. `git diff --check` succeeds.
- `./.venv/bin/python manage.py check` passes when launched with `DYLD_LIBRARY_PATH=/opt/homebrew/lib`, which exposes the already-installed Homebrew GLib libraries to WeasyPrint.
- The local Django server starts with the same environment setting, and Chrome headless rendered the login page successfully. This is a shell/login smoke check only; the authenticated screens and full page-by-page migration still need review.

## Risks and handling

- Bootstrap classes and plugins are used across the templates. Keep them until each dependent workflow has been migrated and verified.
- Dynamic Django template branches can hide class names from Tailwind source scanning. Use static complete class names or explicit source/safelist entries; avoid class names assembled from fragments.
- The app has separate main and ticket shells. Migrate both against the same tokens to prevent them from drifting.
- A full page migration is broad. Use the shell pilot as a quality gate, then continue by app group with the checklist and working rollback snapshot.
