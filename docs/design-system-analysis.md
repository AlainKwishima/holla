Design System Analysis

**Source reviewed:** `design-system.md` supplied by the user
**Purpose:** explain the design system’s intent, rules, internal relationships, and implementation considerations. This is an analysis of the attachment; it does not apply the design to application screens.

## Executive understanding

The document specifies a reusable visual language for institutional and administrative software. It aims to make dense operational interfaces feel calm and legible through white panels, a pale workspace, thin borders, restrained elevation, and one recognizable blue brand color. Green, yellow, and blue/red tints carry status meaning. Quicksand supplies a friendlier tone while a compact type and spacing scale supports data-heavy screens.

The system is light-first but defines a dark palette too. It covers semantic colors, charts, typography, spacing, responsive layout, the application shell, borders and elevation, controls, motion, icons, accessibility, localization, print, and Tailwind v4/vanilla CSS tokens. It is a visual specification, not a component API or page design.

## Visual grammar

- **Surfaces:** white is the page and panel color; `#FAFAFA` is the workspace canvas. Neutral fills distinguish secondary, muted, and hover areas.
- **Hierarchy:** prefer surface contrast and hairline borders. Use small shadows for defined cards and stronger shadows only for floating menus, dialogs, and sheets.
- **Brand:** institutional blue `#1C5FAD` is the main accent for headings, primary actions, focus, and active states.
- **Semantics:** statuses use a lightly tinted background, stronger foreground text, and optionally a dot. Shape and text accompany color.
- **Shape:** a 10 px base radius scales from 6 px compact elements to 14 px feature cards; status chips use pill radii.
- **Interaction:** controls target 32/36/40 px heights, with 44 px minimum touch height on mobile. Hover, focus, disabled, invalid, loading, and overlay states are defined.

## Color model

The tokens are named by use rather than by hue. `background`, `surface`, `card`, `popover`, `foreground`, `muted`, `accent`, `border`, `input`, and `ring` make components themeable without hard-coded colors. Brand blue is the primary token in both modes. In dark mode, neutrals invert while the blue remains.

The chart palette supplies five series colors, with an extended categorical sequence for more series. Separate pastel pairs give deterministic backgrounds and foregrounds for initials or identity tiles. The light and dark chart palettes intentionally vary by mode.

### Consistency and contrast points to resolve before implementation

1. **Dark primary text:** the table sets dark-mode `--primary-foreground` to `#18181B`, then explicitly recommends `#FAFAFA` on the blue primary fill because it has much better contrast. The token sheet already uses the lighter value. Standardize on `#FAFAFA`.
2. **Semantic statuses reuse categorical chart colors:** success is mapped to `--chart-4` and warning to `--chart-1`. In dark mode those become purple and blue, respectively, so status meaning changes with the theme. Keep chart series colors independent and define stable `--success`, `--warning`, `--info`, and `--destructive` tokens for statuses.
3. **Sidebar primary differs from page primary:** light `--sidebar-primary` is near-black while `--primary` is blue. This may be deliberate, but it conflicts with the stated single strong brand anchor unless sidebar-primary is limited to a different control role.
4. **Small-text contrast:** using the document’s sRGB hex colors, `#F54900` warning text on white is about 3.60:1 and `#01A64E` success text is about 3.20:1. Both are below the usual 4.5:1 AA target for normal text. The listed alternatives `#A16207` and `#15803D` are stronger candidates. `#E7000B` on white is about 4.77:1.
5. **Status surfaces:** 10% tints are visually subtle and can vary with the underlying surface. Keep the foreground label and/or dot, and check contrast in both themes; do not rely on the tint alone.

## Typography

Quicksand is the primary humanist sans, with system-font fallbacks; Source Code Pro is preferred for code and identifiers. Headings, table headers, and KPI numerals are bold and generally brand blue. Body text stays neutral. Secondary copy uses muted gray. Numeric columns use tabular figures.

The scale is compact: 10–11 px metadata, 12 px captions and badges, 14 px default body/control text, 16–18 px panel titles, 20–24 px view headings, and 24–30 px hero headings. Mobile form controls are specified at 16 px to avoid browser zoom. Long-form and A4 print rules are included separately.

The token example loads Google Fonts remotely. For an offline, privacy-sensitive, or government deployment, self-host approved font files and retain the stated system fallbacks.

## Layout and responsive behavior

The base rhythm is 4 px. Sections use 16 px vertical spacing on mobile and 24 px on larger screens; workspace padding is 12–16 px. Auto-grid examples use minimum column widths of 150, 250, or 400 px.

Breakpoints are 640, 768, 1024, and 1280 px. The shell describes a 272 px expanded rail, 48 px collapsed rail, 288 px mobile drawer, and 56/64 px sticky header. Content is expected to scroll inside a viewport-locked shell. Auth flows are centered and width-capped; drawers, dialogs, and sheets have explicit maximum sizes.

The viewport-lock rule (`100svh` with hidden outer overflow) needs care on mobile when the on-screen keyboard is open. Ensure the internal content region remains scrollable and that forms and dialogs remain reachable at short viewport heights.

## Accessibility, motion, and localization

The system calls for visible blue focus rings, assertive inline error announcements with `aria-invalid`, labels for icon-only controls, and respecting reduced-motion preferences. It sets a 44 px mobile touch minimum. It also specifies a Ctrl/Cmd+E rail shortcut, though it does not define collision handling or announce the current rail state.

Internationalization guidance covers variable-length translations, wrapping table content, truncating navigation labels, and using `Intl.NumberFormat` with tabular numerals. The design system does not specify a full contrast matrix, keyboard patterns for menus/dialogs, focus trapping/restoration, or screen-reader behavior for status dots; those need component-level requirements.

Motion uses 150–200 ms for simple state changes, 300 ms for larger transitions, and separate open/close durations for sheets. Skeletons and spinners communicate loading; toasts use popover surfaces.

## Implementation interpretation

Treat the CSS variables as the source of truth. Components should consume semantic tokens, not raw palette values. Build neutral card/input/button primitives around the radius, border, elevation, state, and sizing scales; then apply role-specific styling for tables, status chips, navigation, KPI cards, charts, overlays, and print views.

The final token sheet combines vanilla CSS custom properties with Tailwind v4’s `@theme inline`. `@theme` is Tailwind-specific; a vanilla-CSS or Bootstrap application can use the custom properties and omit that block. The examples use OKLCH, so provide the listed hex values as fallbacks if supported browsers are uncertain.

## Fit with Holla

Holla is currently a Django application using older Bootstrap-era static assets, not a Tailwind v4 frontend. The design tokens and principles can be translated into CSS variables and existing templates incrementally, but the Tailwind mapping block cannot be pasted in as-is. Font hosting, dark-mode activation, navigation layout, and responsive behavior would need explicit integration work. This analysis does not change Holla’s UI.

## Adoption checklist

- Choose one canonical light/dark semantic token set and resolve the inconsistencies above.
- Keep semantic status colors stable between themes and verify small-text contrast.
- Self-host the fonts where remote Google Fonts are unsuitable.
- Translate only the CSS variable layer when using Bootstrap; include Tailwind `@theme` only in a Tailwind v4 build.
- Implement the 4 px rhythm, responsive shell, accessible focus/errors, reduced motion, and touch sizing as component rules.
- Test dense tables, translated labels, mobile keyboard use, dark mode, and printed A4 reports before broad rollout.
