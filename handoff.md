# Handoff — Stage 1 & Stage 2 Complete (AIS Airways Flughafen Zürich Design System)

**Status:** Stage 1 tweaks & Stage 2 complete and verified (`13/13` Django tests passing, static QA checks passed).

## Modified Files
- `airport/views.py`: Added live `?q=` search across `flight_list`, `departure_list`, and `references`; added elided `page_range` / `ellipsis` and clean querystring helpers (`query_no_sort`, `query_no_status`, `query_no_active`).
- `airport/static/css/style.css` (`?v=56`): Updated `--corridor: 1220px` and `.nav-links a` (`17px`, weight `500`); added `--border-row`, WCAG 2.1 AA rectangular badge tokens (`--status-ok-*`, `--status-info-*`, `--status-delayed-*`, `--status-cancelled-*`, `--status-muted-*`), `.control-bar`, `.search-field`, `.dd-wrap` / `.dd-trigger` / `.dd-panel` / `.dd-item`, `.htmx-progress-track`, borderless `32×24` airline logo slot + `28×28` fallback, `.board-pagination`, and `.empty-state`.
- `airport/templates/airport/base.html`: Bumped `style.css?v=56`; ensured HTMX `afterSwap` re-initializes icons for `#references-results`.
- `airport/templates/airport/_hero_board.html`: Removed `.terminal-sign-count` and duplicate hero search bar.
- `airport/templates/airport/_board.html`, `_board_pagination.html`, `_pager.html`: Pure rectangular `.st` badges (zero dots/icons), `inline-flex` logo fallbacks, elided pagination with `Показано start–end из total`, and centered `.empty-state` without empty table headers.
- `airport/templates/airport/departure_list.html`, `flight_list.html`, `references.html`, `search.html`, `users.html`, `flight_detail.html`: Replaced flat filter pills with Alpine+HTMX ARIA click-dropdowns and `40px` live search, stripped all numeric counters from filters/tabs/titles, unified Segmented Control (`40px`) on `/references/`, and unified rectangular status badges across every page.

## Verification Status
- `$env:USE_SQLITE='1'; python manage.py test`: **13/13 passed (`OK`)**.
- Static QA gate (`qa_stage2.py`): zero `font-mono` / `--mono`, zero `rgba(0,0,0,...)`, zero numeric counters in filters/tabs/titles, zero dots inside `.st` badges, `--corridor: 1220px`, `nav` `17px / 500`, `4px` status badges.
