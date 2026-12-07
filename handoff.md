# Handoff — v63 High-Contrast #141624 Typography & Airline Copywriting

**Status:** Complete and verified (`13/13` Django tests passing, static & render QA passed).

## Modified Files
- **`airport/static/css/style.css` (`?v=62` in `base.html`)**:
  - Added `--text-body: #141624` for high-contrast reading text across `.sub`, `.empty-state-desc`, `.z-lead`, `.z-prose`, `.z-list li`, `.z-acc-body`, `.z-meta-sub`, `.z-detail-route`, and `dialog.dialog header p` (reserving `#55618C` for metadata and column labels).
  - Updated Zurich accordion & section typography: `.z-heading` (`34px`/`36px`, `font-weight: 400`), `.z-lead` (`16.5px`/`17px`), `.z-acc-stack` (`gap: 10px`), `.z-acc-btn` (`min-height: 84px`, `28px 36px` padding, `19px`/`20px` `font-weight: 700` `-0.015em`), `.z-acc-chev` (`stroke-width: 2.2 !important`), and `.z-acc-body` (`16px`, `line-height: 1.6`).
- **`airport/templates/airport/base.html`**:
  - Switched Inter Google Fonts stylesheet to `https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap` and bumped `style.css?v=62`.
  - Replaced technical footer copy with clean airline copy (`Информация`).
- **`airport/templates/airport/search.html`**:
  - Rewrote «Полезная информация» heading, intro paragraph, 3 accordions, and «Справочная AIS Airways» metadata card in plain, crisp airline language (`Местное время аэропорта`, `Тенге (₸)`, `Справка в PDF`, `Автоматически`).
- **`airport/templates/airport/flight_detail.html`, `references.html`, `flight_form.html`, `departure_form.html`**:
  - Simplified labels and helper descriptions to natural airline wording.
