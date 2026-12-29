# Holla Interface Redesign

Plan a focused visual redesign of Holla’s dashboard, sidebar, top navigation, and login page using `/Users/store/Documents/filvista/design.md` as the visual reference. The redesign should make these screens feel cohesive and polished while preserving Holla’s working call center, access, and sign-in behavior.

## In scope

- Dashboard layout, cards, charts, data context, empty states, and responsive behavior.
- Shared desktop and mobile sidebar and top navigation, including role-specific links, the agent queue switch, call dial, wallboard, theme control, notifications, account menu, and logout.
- Login page layout, branding, form, error and recovery states, and responsive behavior.
- Shared visual tokens and styles needed by these four surfaces.
- Rendered review at representative desktop, tablet, and phone widths, in light and dark themes, plus interaction and keyboard checks.

## Design direction

- Apply the reference’s DM Sans type, Filvista blue `#4165B7`, white and pale blue-gray light surfaces, navy dark surfaces, quiet borders, restrained shadows, and 16px card corners.
- Use a 248px desktop sidebar, an 80px top bar, and a spacious content region, adapting those measurements responsively.
- Treat the Filvista dashboard structure as a visual hierarchy reference. Use Holla’s real call, case, ticket, source, QA, workforce, and report data; do not add Filvista-only visit, branch, tier, or escalation workflows.

## Boundaries

- Preserve Django templates, existing URLs, form behavior, role checks, permissions, theme switching, and call center interactions.
- Keep the redesign limited to the dashboard, shared shell, and login page. Other application pages may receive shared-shell styling, but are not part of this redesign pass.
- The reference names Filvista as the brand, while Holla currently displays Holla and National Land Authority identity. Branding choice remains open below.

## Decision

- Keep the Holla and National Land Authority name and logo. Apply the Filvista visual system and layout while retaining Holla’s own content, routes, and call center controls.

## Planned work

1. Compare the four Holla surfaces with the reference and inventory their routes, role variations, assets, and interactions. Record a visual baseline.
2. Resolve the branding boundary and map reusable Filvista tokens and assets to Holla’s existing Django shell.
3. Rework shared navigation and layout first, preserving every role-sensitive link and call-center control. Verify desktop, mobile, keyboard, theme, and menu behavior.
4. Rebuild the dashboard composition with Holla’s real metrics and existing destinations. Keep truthful reporting context and accessible chart values; verify empty and populated states.
5. Rework the login page using the same visual system while preserving authentication, error messages, password visibility/recovery, and redirects.
6. Render and inspect all four surfaces at 320px, 390px, 768px, and desktop widths in both themes. Fix visible spacing, clipping, overflow, focus, contrast, and interaction regressions.
7. Run only relevant Django checks and browser smoke checks, then report verified behavior and remaining limitations.

## Completion evidence

- The four target surfaces visibly share the reference’s typography, color, card, spacing, and navigation system.
- Existing Holla/NLA content, roles, routes, call controls, login behavior, and theme switching work as before.
- Desktop, tablet, and phone renders have no horizontal overflow or clipped controls; keyboard focus and contrast remain clear in both themes.
- Relevant checks pass, and any integration or browser limitation is stated plainly.

## Execution record

- Rebuilt the dashboard, shared navigation shell, and login screen with Holla/NLA branding and the Filvista visual system.
- Kept existing Django routes, role-based navigation, account actions, call dial, theme switch, dashboard destinations, and login form behavior.
- Rendered dashboard and login in light and dark themes. Checked the dashboard at desktop and phone widths, plus the drawer open and Escape-close behavior. No horizontal overflow was observed at 1440px or 390px; earlier checks also covered 768px and 320px.
- The mobile drawer exposes its expanded state, moves focus into navigation, closes on Escape, and returns focus to its toggle.
- Focused Django tests passed (4 tests). JavaScript syntax checks and `git diff --check` passed.
- Impeccable’s targeted scan is clean after removing decorative one-sided stripes. Its static template scan still reports that it cannot resolve Django `{% static %}` stylesheet expressions, so the full rendered browser checks remain the stronger style verification for these pages.
