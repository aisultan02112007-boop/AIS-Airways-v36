# Handoff — v61 Flughafen Zürich Two-Tier Adaptive Layout System

**Status:** Complete and verified (`13/13` Django tests passing, CSS/HTML/render QA passed, live HTTP 200).

## Modified Files
- **`airport/static/css/style.css` (`?v=60` in `base.html`)**:
  - Preserved `--corridor: 1360px` wide layout on `/departures/` and `/schedule/`.
  - Added Centered Editorial Layout (`.z-editorial` `820px`, `.z-offset` `48px` desktop offset, `.z-band` / full-bleed `.z-band-soft` `#F7F7FB` bands), Block A (`.z-heading`, `.z-prose`, `.z-list`), Block B floating frameless white accordions (`.z-acc-stack`, `.z-acc-item`, `.z-acc-btn`, CSS grid-rows collapse `.z-acc-collapse`), Block C structured key-value card (`.z-meta-card`, `.z-meta-row`), centered `.ref-shell` (`1040px`), and narrowed `.form-shell` (`720px`).
- **`airport/templates/airport/search.html`**: Added full-width `#F7F7FB` reference band below search/results featuring Block B floating accordions (Alpine `openIdx`, links to `/flights/`, `/departures/`, `/references/`) and Block C «Справочная служба AIS Airways» card.
- **`airport/templates/airport/flight_detail.html`**: Converted to the `820px` Centered Editorial Layout with borderless `.z-detail-head`, `#F7F7FB` band + Block C «Параметры маршрута» metadata card (including intermediate stops if present), and the frameless internal-scroll «Последние вылеты» list below.
- **`airport/templates/airport/references.html`**: Wrapped in `.ref-shell` (`max-width: 1040px; margin: 0 auto`) keeping underline tabs, 40px search, and IATA-first tables intact.
