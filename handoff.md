# Handoff — v59 «Последние вылеты» Internal Scroll & Balanced Grid

**Status:** Complete and verified (`13/13` Django tests passing, HTML & CSS QA passed, live HTTP 200).

## Modified Files
- **`airport/templatetags/airline_tags.py`**: Added `format_kzt` template filter formatting thousands with a non-breaking space (`15\u00a0900`).
- **`airport/static/css/style.css` (`?v=59` in `base.html`)**: Added frameless `.rd-scroll-wrap`, `.rd-scroll-box` (`max-height: 400px`, `overflow-y: auto`, `overscroll-behavior: contain`, ultra-thin `5px` scrollbar with transparent track), bottom `.rd-fade` gradient overlay, sticky `.rd-table thead th`, full-width balanced columns (`24% / 16% / 20% / 24% / 16%`), `14px` tabular numbers with `.rd-weekday` muted suffix, and `.rd-edit-link` micro-shift on row hover.
- **`airport/templates/airport/flight_detail.html`**: Replaced the «Последние вылеты» table with `.rd-scroll-wrap`, `.rd-scroll-box` (Alpine `checkScroll` hiding `.rd-fade` at bottom or when short), `format_kzt` price formatting, rectangular `.st` status badges, and short weekday display (`d.m.Y · D`).
