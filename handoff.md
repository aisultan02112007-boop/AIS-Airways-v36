# Handoff — v57 Rollback & Frameless White Canvas Controls (AIS Airways)

**Status:** Complete and verified.

## Summary of Changes (v57)
- **`airport/static/css/style.css` (`?v=57` in `base.html`)**:
  - Restored wide Zurich corridor (`--corridor: 1360px`) and generous board column proportions.
  - Restored calm, light flight-board typography (`thead th` `13.5px` weight `400` sentence-case, `td` padding `24px 20px`, rows `94px`, times `27px` weight `400`, destinations `23px`/`22px` weight `500`, flight numbers & prices `18px` weight `400`, left-aligned prices).
  - Stripped gray control-bar background wash and top/bottom borders (`.board-sticky-bar`, `.control-bar-inline`, `.toolbar` sit directly on `#FFFFFF`).
  - Made click-dropdown triggers (`.dd-trigger`) completely transparent and frameless in rest state (`background: transparent; border: none; box-shadow: none`), with subtle `var(--bg-surface-soft)` (`#F7F7FB`) fill only on `:hover` / `[aria-expanded="true"]`, `#55618C` prefix, `#0A0A82` weight `500` value, `#868FB0` chevron, and clean popover `.dd-panel`.
  - De-boxed `.sliding-tabs` and `.code-pill` on `#FFFFFF`.
  - Preserved strict rectangular `.st` status badges (`border-radius: 4px`, WCAG 2.1 AA tokens) and `17px` (`500`) navbar links.
- **`airport/templates/airport/_hero_board.html`, `departure_list.html`, `flight_list.html`**:
  - Restored the Hero search pill (`.hero-search-pill` + `.search-popover`) with instant filtering and 300ms debounced server HTMX filtering (`?q=`), zero counters in Hero or control bar.
  - Moved frameless `Статус:` and `Сортировка:` click-dropdowns cleanly onto the open `#FFFFFF` control bar.
- **Airline Logos (`_board.html`, `flight_list.html`, `references.html`, `flight_detail.html`, `base.html`)**:
  - Set `alt=""` and `decoding="async"` on airline logos (`loading="lazy"` removed) with `checkAirlineLogos()` fallback so raw `"Логотип FlyArystan"` alt text never renders in rows.
- **`references.html`, `search.html`**:
  - Restored `_quick_search.html` on `/references/` with frameless `.sliding-tabs` and zero counters; removed `.finder-meta` filter counter on `/search/`.
