# Handoff — v60 Unified Wide-Body Aircraft Fleet & Centered Tail Logo

**Status:** Complete and verified (`13/13` Django tests passing, SVG tail-logo geometry QA passed).

## Modified Files
- **`airport/templates/airport/_hero_board.html`**:
  - Replaced the thin `/schedule/` (`hero_tab == 'flights'`) aircraft SVG with a unified wide-body twinjet matching the stout proportions, wing thickness, `#475280` turbofan intakes + 4-pane cockpit glazing, `#7D88B2` perspective windows, and clean nose/fuselage of the `/departures/` aircraft — naturally modeled in a **down-right** descending approach perspective with an unobstructed `#0A0A82` tail fin on the upper-left.
  - Scaled `#ais-logo` inside `<clipPath id="schedule-tail-clip">` down to `width="22" height="10.8"` (~47% of the tail chord) centered in the upper-middle third `(98.5, 76)` tilted `rotate(16 98.5 76)` with >9px `#0A0A82` breathing room on every edge.
