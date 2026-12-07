# Handoff — v62 Zurich Accordion Proportions & Smooth Downward Motion

**Status:** Complete and verified (`13/13` Django tests passing, static & render QA passed).

## Modified Files
- **`airport/static/css/style.css` (`?v=61` in `base.html`)**:
  - Updated `.z-band-soft` padding (`64px 32px 80px`), `.z-heading` (`32px`/`36px`, `font-weight: 400`, `-0.02em`), added `.z-lead` (`margin: 20px 0 40px`, `max-width: 660px`, `15px`/`16px`).
  - Refined `.z-acc-item` to strict Swiss `4px` corners with `#FFFFFF` over `#F7F7FB` and layered indigo shadow (`0 4px 20px rgba(10, 10, 130, 0.04)` / hover `0 8px 26px rgba(10, 10, 130, 0.07)`), `12px` stack gap, spacious `.z-acc-btn` (`min-height: 80px`, `18px` `600`), generous `.z-acc-body` padding (`8px 40px 40px` desktop), and smooth downward CSS Grid-row + opacity/translateY reveal (`340ms cubic-bezier(0.22, 1, 0.36, 1)`).
  - Deduplicated `.nav-search-slot` rule so only the top-level desktop+responsive rule remains.
- **`airport/templates/airport/search.html`**:
  - Changed accordion initial state to closed (`openIdx: -1`).
  - Added offset introductory paragraph `.z-lead` below `.z-heading` and `.is-open` state binding on `.z-acc-item`.
