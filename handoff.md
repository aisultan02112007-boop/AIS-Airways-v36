# Handoff — Stage 1 of 2 (AIS Airways UI Foundation & Flughafen Zürich Architecture)

**Status:** Stage 1 complete and verified (`13/13` Django tests passing, static QA checks passed).

## Modified Files
- `airport/static/css/style.css` (`?v=55`): Semantic `:root` design tokens, Josh Comeau layered tinted shadows, `Inter` + `tabular-nums` + `"ss04" 1` typography (zero `font-mono` / `--mono`), wide `1360px` Zurich navbar, `#FFFFFF` open canvas, `--bg-control-wash` bar, sticky `thead th` with `inset` hairline, and two-container aircraft motion rules.
- `airport/templates/airport/base.html`: Synchronous FOUC-prevention script inside `<head>` (`sessionStorage.ais_last_path` -> `html.skip-plane-intro`), unified inline SVG sprite `<symbol id="ais-logo" viewBox="0 0 348 170" fill="currentColor">`, `<use href="#ais-logo">` in navbar/footer, `IntersectionObserver` sentinel logic (`window.initStickySentinels`), and HTMX partial-swap integration.
- `airport/templates/airport/_hero_board.html`: Independent static cloud layer, `.plane-entrance` -> `.plane-float` two-container SVG aircraft wrappers, `/schedule/` single `<clipPath id="schedule-tail-clip">` tail logo with clean nose, `/departures/` clean nose cone & `#0A0A82` tail, softened `#475280` turbines and `#7D88B2` windows.
- `airport/templates/airport/departure_list.html`: Added `<div class="sticky-sentinel" data-sticky-sentinel aria-hidden="true"></div>` above `.board-sticky-bar`; Hero kept outside `#board-zone-target`.
- `airport/templates/airport/flight_list.html`: Added `<div class="sticky-sentinel" data-sticky-sentinel aria-hidden="true"></div>` above `.board-sticky-bar`; Hero kept outside `#board-zone-target`.

## Semantic CSS Design Tokens (`:root` in `airport/static/css/style.css`)
- **Surfaces:** `--bg-canvas`, `--bg-surface-soft`, `--bg-control-wash`, `--bg-accent-tint`
- **Typography & Brand:** `--font-sans`, `--text-primary`, `--text-input`, `--text-secondary`, `--accent-brand`, `--accent-brand-hover`, `--accent-ring`
- **Borders:** `--border-subtle`, `--border-control`
- **Semantic Statuses (WCAG AA):** `--status-delayed-text`, `--status-delayed-bg`, `--status-cancelled-text`, `--status-cancelled-bg`, `--status-dot-ok`
- **Aircraft Palette:** `--plane-tail`, `--plane-turbine`, `--plane-window`, `--plane-shade`, `--plane-shade-deep`
- **Tinted Shadows:** `--shadow-color`, `--shadow-pill`, `--shadow-pill-hover`, `--shadow-dropdown`, `--shadow-sticky`

## Key Structural & Component Classes for Stage 2
- **Top Utility Bar:** `.top-utility`, `.top-utility-in`, `.live-badge`, `.live-dot`, `.top-clock`
- **Navbar:** `.site-nav`, `.nav-in`, `.brand`, `.brand-mark`, `.brand-svg`, `.nav-links` (`.on` / `[aria-current="page"]` with `::after` 2px bottom edge), `.nav-right`, `.nav-pill-btn`, `.nav-pill-icon`
- **Hero & Aircraft:** `.hero-departures`, `.hero-clouds-bg`, `.hero-search-pill`, `.plane-entrance`, `.plane-float`, `html.skip-plane-intro`
- **Control Bar & Sticky Table:** `.board-zone`, `.board-zone-in`, `.sticky-sentinel` (`[data-sticky-sentinel]`), `.board-sticky-bar` (`.is-stuck`), `.seg`, `.pager-pill`, `.board-frame`, `.scroll`, `table.board`, `table.plain`, `thead th`, `.st` (`.st-scheduled`, `.st-delayed`, `.st-cancelled`, `.st-departed`)

## Verification Status
- `$env:USE_SQLITE='1'; python manage.py test`: **13/13 passed (`OK`)**.
- Static QA gate: zero `font-mono`/`--mono`, zero `rgba(0,0,0,...)` shadows, zero `overflow: hidden` on table ancestors, `<clipPath id="schedule-tail-clip">` contains direct `<path>` only.
- Live server CSS check (`http://127.0.0.1:8000/static/css/style.css?v=55`): pending post-commit HTTP 200 verification.
