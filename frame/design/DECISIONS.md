# V3 design — decisions log

The design agent's memory: every choice, dated, with its reason. Newest last. Project-wide decisions are in
`docs/technique/V3_SPECIFICATION.md`; the frame's in `frame/DECISIONS.md`.

- **23 Oct 2026 — Role taken** by the frame agent, on top of the frame (asked by the ergonomics session), in the frame's
  workspace; this file is its own memory, apart from the frame's.
- **23 Oct 2026 — Lot 1 (reading)**: [READING.md](READING.md). Proposed, awaiting the go:
  - one token set `--sog-*` (colours with `link`, `focus`, `surface-2`, overlays, type scale, space, shape, density,
    chart colours); a design sets tokens and nothing else, a module never overrides one;
  - V2's flat and textured designs become token sets (textured: `--sog-radius: 0`, their fonts); phone skins are
    dropped, V3 being phone-first in every design; no after-the-fact DOM decoration;
  - day / night from `prefers-color-scheme`, overridable in Settings; print in the frame;
  - V2's line icons as `frame/lib/icons.js`, instead of the menu's emoji;
  - the primitives that modules built by hand (headings, folded section, tabs / steps, field grid, columns, sticky bar,
    table, tiles, row list, dot / badge, toolbar, callout) move into the frame; duplicates go back to `f-warn`,
    `f-dl`, `f-muted`; `f-btn` is defined;
  - 44 px targets everywhere and 16 px field text on touch screens (iOS zooms below that).
- **23 Oct 2026 — Survey method**: 7 screens × 2 widths × day / night × 2 token sets (today's, and a Cabinet set applied
  over the tokens for the survey only), captures in a dedicated Chrome. Hard-coded colours are found by replacing every
  token twice and keeping the colours that do not move. Canvas colours are not seen by that probe: they are read in
  the code.
- **23 Oct 2026 — Lot 1 validated** by the ergonomics session:
  - designs `standard`, `cabinet`, `field` first, the others later;
  - tokens only in lot 2 (textures as images later, if the user asks for them);
  - **44 px targets everywhere**: this corrects the role file's 40 px;
  - print: the mission report first.
- **23 Oct 2026 — Lot 2, tokens and designs** (`frame/design/tokens.css`):
  - The proposed set, every token in every design, day and night; the radius is 0 in `cabinet` and `field`.
  - Night sets are wrapped in `@media screen`, so print always takes the day's ink without a second palette.
  - Every set declares all its colours, fonts and radii, so a block can carry `[data-design][data-tone]` (the demo
    page shows six panels side by side).
  - `field` has a day set (khaki plate) and a night set (olive steel); in V2 it was always dark.
- **23 Oct 2026 — One entry point**: `frame/frame.css` imports `design/tokens.css` and `design/primitives.css`.
  - Any page that already loads `frame.css` (the Pilot application, maps' test page) gets everything with no change.
  - The imports carry no `?v=` stamp: the launcher stamps only HTML, scripts and V2's design sheets, and a constant
    stamp would let the browser keep a stale copy. Without one they are revalidated; the service worker keeps them.
- **23 Oct 2026 — Primitives moved up** (`frame/design/primitives.css`):
  - new: headings, `summary` for every `details` (44 px, the frame's chevron), `f-tabs`, `f-steps`, `f-grid` /
    `f-full`, `f-cols`, `f-bar`, `f-table` / `f-scroll` / `f-num`, `f-tiles`, `f-list` / `f-item`, `f-dot` /
    `f-badge`, `f-tools`, `f-callout`, `f-btn`, `f-ok` / `f-err`, links, focus ring;
  - existing (cards, fields, checks, `f-dl`, messages) moved from `frame.css`;
  - `frame.css` keeps the chrome, with its shadows, veil and note text on tokens and 44 px note buttons.
  - Buttons keep their default display: only `.f-btn` is a flex box, so full-width buttons aligned left stay so.
- **23 Oct 2026 — Fields at 16 px everywhere**, not only on touch screens: one rule, and iOS no longer zooms on focus.
- **23 Oct 2026 — Icons**:
  - `frame/lib/icons.js` (owner: design) is an ES module with V2's 53 line icons plus `menu`;
  - the frame loads it at start, draws the menu verbs with it (`APP.modules[].icon` is now an icon name) and puts
    icons on the header's menu, help and settings buttons;
  - the header's icon buttons are 44 px squares, and the sync label stays on one line, shortened if needed (the help
    button had made the header wrap at 375 px).
- **23 Oct 2026 — Design choice**:
  - `device/design.json` (`{ design, tone: auto | day | night }`, cache policy), written by the Settings card through
    `ctx.saveDesign`;
  - `applyDesign` writes an attribute only when it changes, mirrors the choice in `localStorage` (`sogFrame:design`)
    and sets `theme-color` from `--sog-surface`;
  - an inline line in `frame/index.html` applies the mirror before the first paint;
  - the file stays the truth: the mirror alone is replaced by it at start.
- **23 Oct 2026 — Print**: `@media print` in the primitives (day ink, white, no chrome, bars or buttons, one column,
  cards not cut). The frame opens folded sections on `beforeprint` and closes them on `afterprint`: a reaction to an
  event, not an after-the-fact rewrite.
- **23 Oct 2026 — Corrections left to the modules**, sent to their agents through the ergonomics session:
  - fuel and report: their own sticky-bar shadow `#0002` (→ `.f-bar`);
  - maps: canvas colours (white profile and halos at night, light accent copied by value) → tokens;
  - report: the bookmarklet chip under 44 px;
  - every module: its own headings, tabs, grids, tables, `xx-warn`, `dl`, `xx-muted`, to replace by the primitives
    (they keep working until then).
  - The frame fixed what was its own: `summary` at 44 px everywhere (fuel's "Detailed route" included), links, fields.
- **23 Oct 2026 — Tests of lot 2**:
  - `labs/design_primitives.html` (archived on 11 Nov 2026 in `_archives/2026-11-11_labs/`): six panels, 54 icons, folded sections 44 px, fields 16 px, no horizontal scroll;
  - the survey again: 7 screens × 375 / 1280 px × day / night × three designs (84 captures), no JavaScript error,
    no horizontal scroll;
  - every DOM colour follows the tokens (probe on every colour token), except fuel's and report's own bar shadow;
  - radii 0 in `cabinet` and `field`, except maps' credit (3 px, the module's).
- **23 Oct 2026 — Container queries for the widths of a pane** (user bug: "maps + three blocks side by side do not
  work" in the dual view):
  - The cause: `f-cols` and the modules' own rules were `@media (min-width: 980px)`, decided on the window. In the
    dual view Fuel had half of a 1280 px screen and squeezed three blocks into 506 px.
  - Now `.f-view` and every `.f-module` are containers. `f-cols`, the help tables and the roadmap (`.f-doc`, `.f-rm`)
    use `@container`. The threshold of `f-cols` is a 900 px wide pane: at 1280 px full screen a module is about
    1020 px wide (three columns), in the dual view 506 px (one column).
  - Audit of every width `@media`:
    - device, kept: the header (back link instead of the name), hiding the pane and its button under 980 px, the
      phone layout and drawer;
    - pane, moved to `@container`: `f-cols`, `.f-doc` tables, `.f-rm` roadmap; report's and flightlog's own
      `@media (min-width: 980px)`, sent to their agents.
    - `f-grid` and `f-tiles` were already intrinsic (auto-fit).
  - No module uses `position: fixed`, which a container would capture.
  - Tests:
    - Fuel and Report at 1280 px full screen: three columns;
    - in the dual view: one column, and the Map keeps its half (506 px each);
    - at 375 px: one column;
    - no horizontal scroll, no JavaScript error.
- **23 Oct 2026 — Icon added by maps** (lot 5d, `13b32160b`): `wand-sparkles`, for the Auto mode of the map modes
  selector. It follows the set's rules: paths only on the 24 px grid, no colour or stroke of its own. `map`, `plane`
  and `chevron-down` were already there.
- **23 Oct 2026 — "Metro" mock-up, on the user's request** ("on a branch, propose a Metro mock-up; once the frame is
  amended, we will decide the tokens"). Branch `v3-metro`, nothing pushed. **Mock-up, pending decision.**
  - What it is: a design `metro` (`tokens.css`, day and night, `DESIGNS` in `frame/app.js`, so it appears in the Settings
    Design card and persists like the others); its frame rules in `frame/design/metro.css` (all behind
    `[data-design="metro"]`, screen only); a demo page, `frame/design/demo_metro.html`, to open first.
  - What it does: flat colour blocks, square corners, no shadow, system fonts (`Segoe UI` first, no web font); page title
    (the module's `h1`) twice as large, light, left-aligned, in the module's colour, no card; section headings (`h2`)
    as pivot headings; small headings in discreet capitals; flat 2 px-outlined buttons, the primary one filled with the
    module's colour; fields on a flat grey with a 2 px bottom rule (the module's colour while typing); numbers tiles as
    colour blocks; table header ruled in the module's colour.
  - **One landmark colour per module**: `--sog-module`, `--sog-module-ink`, `--sog-module-text`, in **every** design (equal
    to the accent, link-coloured as text, so a module can use them later); only `metro` makes them visible. The frame
    posts `data-landmark` on `<html>` (`paintModule`, only when it changes; the inline line of `index.html` also reads
    the address, so the first paint has the colour), on each pane and on each menu link, **not** `data-module`: modules
    write selectors such as `[data-module="maps"] …`, which would have spread over the header and the menu (seen on the
    first try: the Map verb turned into a column).
  - Contrast (computed): white on the module colours 5.37 to 7.38 : 1 (WCAG AA 4.5); module colour as text on the
    day's white page 5.37 to 7.38, on a grey card 4.79 to 6.60; at night the lighter text variants 5.20 to 11.03 on
    the night surfaces. Orange had to go dark (`#b34700`): the usual Metro orange fails with white text.
  - **Frame amendments proposed for decision** (each: what, why, cost):
    1. **The page title belongs to the frame**: it writes the verb as the page's `h1` and modules drop their own (today
       each module writes its own `h1`: "Fuel and level", "Mission report", "Map"). Why: a Metro title is the verb,
       identical everywhere, and a single place sets its size, colour and position. Cost: one line in the frame, one
       line out of each module (`fuel`, `report`, `flightlog`, `maps`, `website`), their `DECISIONS.md`; maps' `h1`
       sits in its toolbar. The mock-up styles the existing `h1` and changes no module.
    2. **`data-landmark` and the three module tokens in the frame's contract** (`INTEGRATION.md`): modules may read
       `--sog-module*` for their own accents (a map layer, a chip), never write them. Cost: a paragraph; no behaviour.
    3. **A tint on the header and on the system bar** (`theme-color` now follows the header's real colour, not
       `--sog-surface`): the colour of the module on screen. Cost: `paintBar` in the frame; identical in the other
       designs (the header is still the surface colour).
    4. **Verb blocks in the drawer** (two per row, 104 px, icon and verb; the last odd one full width) and a rail on a
       screen. Why: the verbs become the application's home on a phone, with the colours learned by sight. Cost: CSS
       only; it needs the menu to stay at seven verbs or fewer (an eighth makes a fifth row; the drawer scrolls).
    5. **Title tokens**: `--sog-title-size` and `--sog-title-weight` (every design: 1.25rem and 700, today's look,
       checked pixel for pixel); `--sog-h1` stays the size of figures (`fu-big`, tiles), not of the page title. Cost: two
       tokens, one rule.
    6. **Flat buttons and bottom-ruled fields** are tokenless rules in `metro.css`. If Metro is chosen, either they stay
       in that file (a design owns its rules), or the primitives take tokens (`--sog-btn-border`, `--sog-field-rule`) so
       that every design can use them. Cost of the second: ten lines of primitives, nothing for a module.
    7. **Tiles of numbers** as colour blocks (`.f-tiles`) change the meaning of that primitive: a coloured tile reads
       as a button. Open: keep them, or use a left rule only.
  - **Left open**:
    - the palette (the exact hues, orange in particular; an alternative is dark text on light fills, which breaks the
      "white on colour" rule) and the night fills (the day's, with light text variants);
    - whether the sticky bar (`.f-bar`) takes the module's colour as a block: not done, because its content carries
      status colours (`f-warn`, `f-err`) that would lose their contrast on a colour block; it has a 6 px rule in the
      module's colour instead;
    - titles in lower case (Metro style) and the Segoe UI Light face: on a device without it, the system font at weight
      300 may fall back to regular (the capture machine had no light face);
    - the settings card keeps the grey of `settings`; help and conflicts take it too;
    - no module was changed. Noted for their agents if Metro is chosen: fuel's `+30` / `Now` row overflows its card by
      a few pixels on a phone (also in `standard`); maps' canvas colours are not tokens yet.
  - Checks: `standard`, `cabinet`, `field` identical to the commit before, pixel for pixel (Fuel, Report, Map,
    My flights, menu, 390 and 1280 px, day and night; only the Settings page differs, by the new Metro thumbnail);
    no JavaScript error; no horizontal scroll at 390 px; every target at least 44 px.
- **23 Oct 2026 — "Swiss" and "Cupertino" mock-ups, on the user's decision** (three designs kept for V3: `metro`, `swiss`,
  `cupertino`; `cabinet` goes, `field` may stay — `docs/technique/V3_SPECIFICATION.md` § 10 point 3). Branch `v3-metro`,
  nothing pushed. **Mock-ups, pending decision**, built the way Metro was: token sets first, frame rules only where tokens
  cannot carry the look, everything behind `[data-design="swiss"]` / `[data-design="cupertino"]` and `@media screen`, no
  module touched, system fonts only (no web font).
  - **What changed**: both sets in `tokens.css` (day, forced night, system night; every token declared like the others,
    including the `--sog-mod-*` palettes); both in `DESIGNS` of `frame/app.js` (labels "Swiss" / "Cupertino" in the four
    languages, `textured: false`, so they appear in the Settings Design card and persist like the others); `swiss.css`
    (about 130 lines) and `cupertino.css` (about 190), imported by `frame.css` after `metro.css` and added to `sw.js`; the
    inline first-paint line of `frame/index.html` accepts the two names (without it a reload would paint `standard` first);
    the landmark selectors of `tokens.css` now read `:is([data-design="metro"], […"swiss"], […"cupertino"])` (one block per
    module instead of one per design; Metro unchanged); the demo page takes `?design=metro|swiss|cupertino` (default metro,
    same scenes, the file keeps its name).
  - **Swiss**: tokens — white page, cards white on white, `#0a0a0a` ink, grey `#595959` secondary text, `#ccc` hairlines,
    red `#e30613` (link text `#d70010`), radius 0, `gap` 16 / `gap-l` 28, Helvetica / Arial stack, `title-size` up to 2.75rem
    at weight 700, `h2` / `h3` 0.8 / 0.75rem. Night: `#0a0a0a`, `#f2f2f2`, red `#ff3b47` with **black** ink.
    - Frame rules tokens cannot carry (all in `swiss.css`): header on the page colour with a 2 px black rule and the
      name in spaced capitals; header icon buttons without frame; menu as a plain list (the current verb bold with a 4 px
      rule in its module colour; on a phone large 56 px rows with a hairline); page title margins and line height; `h2` / `h3`
      as small spaced capitals (`title-case` is one token for the three levels, so h1 cannot be left alone); card, tiles,
      list item, sticky bar as a top rule or a bottom hairline instead of a box (a rule on `.f-card` also takes the
      `summary` margins); buttons with a black 1 px border and a red primary; tabs as underlined text; table header as
      small capitals under a black rule; tabular figures on the header and the view (`font-variant-numeric`).
    - Shared with Metro (same rule, written twice): the header name in spaced capitals, header buttons without frame, `h3` as
      muted capitals, `.f-pane h1` at 1.6rem, `h1` line height / margin / `overflow-wrap: anywhere`, table header as small
      capitals under a rule, sticky bar border, outlined buttons, list rows as lines.
  - **Cupertino**: tokens — `#f2f2f7` page, white cards of radius 10 (`radius-s` 6), `#eeeef3` field fill, `#6c6c70`
    secondary text, `#c6c6c8` hairlines, `#007aff` accent, `#0066cc` link, 16 px base text (the other designs 15), no shadow,
    `gap` 16 / `gap-l` 24. Night: `#000` page, `#1c1c1e` cards, `#2c2c2e` fields, `#0a84ff`. Landmark palette: its own
    (darkened iOS hues, white on each 4.85 to 5.99 : 1; lighter variants at night, unused in the day's list).
    - Frame rules tokens cannot carry (all in `cupertino.css`): header icon buttons as blue icons without frame; every
      button as blue text without frame or fill (the primary a filled blue rectangle, radius 10), a light grey fill while
      pressed; tabs and steps as a segmented control (grey track, the current one on a card-coloured thumb, lighter at
      night through `light-dark()`); cards, tiles and fields without a visible border (the "accent" card keeps its
      border; a focused field takes the accent); row lists as one rounded group with hairlines and a chevron on every
      `.f-item` (a pseudo-element in a third 12 px column); menu as a grouped list on a phone (icon in a 30 px square of the
      module colour, hairline starting after the icon, chevron, current verb in link colour), a plain list in the rail on a
      screen (module-coloured icon, current verb blue as today); `h3` as muted capitals; page title spacing.
    - Shared with Metro: header buttons without frame, `h3` as muted capitals, `.f-pane h1` 1.6rem, `h1` spacing, card
      border made transparent, `.f-nav` on the page colour.
  - **Candidates for a token or a primitive** (the same rule written for two or three designs; to settle with point 6 of
    the open points in the specification):
    1. **Section label case**: `h3` (and Swiss's `h2`) as small muted capitals is in all three mock-ups. A pair
       `--sog-label-case` / `--sog-label-spacing` (and a `--sog-label-color`) would remove three rules.
    2. **Button chrome**: Metro 2 px black outline, Swiss 1 px black outline, Cupertino no outline and blue text; one
       `--sog-btn-border` (width, colour) and `--sog-btn-ink` would carry all three (plus today's looks) — the token pair
       already named in the specification (`--sog-btn-border`, `--sog-field-rule`).
    3. **Card chrome**: no border (Metro, Cupertino), a top rule (Swiss): `--sog-card-border` (a shorthand per side) would
       carry the three.
    4. **Header buttons without frame** (all three): a primitive modifier or a token (`--sog-head-btn-border`).
    5. **Pane title size** (`.f-pane h1` 1.6rem, all three): a token `--sog-title-size-pane`, or a container query on the
       title size.
    6. Field chrome (Metro bottom rule, Swiss and Cupertino none or a fill) and the tab / step / row-list looks (pivot
       titles, underline, segmented; left rule, hairline, grouped with chevron) are genuinely per design: they stay rules.
  - **Contrast (computed on the final tokens)**, WCAG ratios, forced night and system night checked identical:
    - Swiss day: red as text 4.88 : 1 on the page and cards, 4.56 on a field; link `#d70010` 5.39 / 5.03; white on the red 4.88.
      Night: red as text 5.63 : 1 on the page and cards, 4.95 on a field; the ink is black on the red, 5.97 (white would be 3.52
      — on `#0a0a0a` a red needs a relative luminance of at least 0.189 to reach 4.5 : 1 as text, and at most 0.183 to reach
      it with white on it: no red does both). Secondary text 7.0 (day) / 7.85 (night); status colours 5.08 to 10.49.
    - Cupertino, **below 4.5 : 1 (kept to the user's hexes)**: day, `#007aff` as text 4.02 on a card, 3.60 on the page, 3.47 on a
      field, **white on `#007aff` 4.02** (the filled buttons); night, white on `#0a84ff` 3.65, `#0a84ff` as text 4.66 on a card
      (passes), 3.82 on a field. Passing: link `#0066cc` 5.57 / 4.99 / 4.81, secondary text 4.52 to 7.31, status colours
      4.99 to 10.39. To pass everywhere: day accent `#0066cc` (white 5.57, on the grey page 4.99); night, black ink on `#0a84ff`
      (5.76). Both are one token each.
  - **Open points**:
    - Swiss: red as the only accent (all modules red) or the module hues on the current verb as now (the mock-up shows the
      Metro hues there, a discreet 4 px rule); card as a top rule (shown) or a hairline box (token only, no rule); the night
      red is lighter than the day's (`#ff3b47` against `#e30613`) and its ink black; `h2` at 0.8rem capitals also reaches the
      help and settings headings; tabs underlined but steps kept as outlined boxes with a red current one; fields keep a
      hairline grey box (no bottom rule); `Helvetica Neue` falls back to Arial / Liberation Sans on Windows, Android and
      Linux (no web font, as decided for the mock-ups).
    - Cupertino: the blue and its contrast (above); **fields are an inset fill without border** (a label-above field in an
      auto-fit grid cannot become an iOS row with a hairline without touching the modules' markup; row separators exist
      for lists, tables and the drawer); a chevron on every `.f-item`, also where it is not navigation; the drawer icon as a
      coloured square (the user's "icon tint") against a tinted glyph only; 16 px base text against 15 elsewhere (checked: no
      overflow at 390 px); `light-dark()` for the segmented thumb needs Chrome 123 / Safari 17.5 / Firefox 120 (older: the
      day's card colour also at night); the toast stays the inverted dark / light bar of the frame.
    - Both: the dual view and the rail were checked at 1280 px only with the Map in the pane; `fuel`'s `+30` / `Now` row still
      overflows its card by a few pixels on a phone in every design; the three-design choice itself is the ergonomics
      session's.
  - **Checks**: the real Pilot application (`frame/index.html`) on `#fuel`, `#maps`, `#report`, `#flightlog`, `#settings` and
    the phone drawer, 390 and 1280 px, day and night, both designs (52 captures): no JavaScript error, no horizontal
    scroll at 390 px, every target at least 44 px. Pixel comparison against the previous commit (served from `git archive`):
    `standard` and `metro` (fuel, map, report, my flights, settings, drawer, 390 and 1280 px, day and night, 44 captures),
    then `cabinet` and `field` (fuel, report, drawer, 390 px, day and night): identical except the Settings page, which gains
    two thumbnails. A few captures differ run to run on unchanged code (async loading; seen between two runs of the previous
    commit), so the ones that differed were repeated three times on each side at 390 px: the stable renderings are identical.
- **23 Oct 2026 — "Material" (Material Design 3) mock-up, on the user's decision** (fourth design kept for V3, after `metro`,
  `swiss`, `cupertino`; `docs/technique/V3_SPECIFICATION.md` § 10 point 3). Branch `v3-metro`, nothing pushed. **Mock-up,
  pending decision**, same pattern: token set first, frame rules only where tokens cannot carry the look, all behind
  `[data-design="material"]` and `@media screen`, no module touched, system fonts only (`Roboto` first when installed, no web
  font; the capture machine has none, so every capture shows the fallback sans).
  - **What changed**: the set in `tokens.css` (day, forced night, system night, every token declared; the six landmark
    selectors now list the four mock-ups); `DESIGNS` in `frame/app.js` (label "Material" in the four languages,
    `textured: false`: it appears in the Settings Design card and persists like the others); the first-paint regex of
    `frame/index.html`; `frame/design/material.css` (168 lines, imported by `frame.css` after `cupertino.css`, listed in
    `sw.js`); the demo page takes `?design=material`.
  - **Tokens**: page `surface` `#fbf8ff`, cards `surface-container` `#f3f0fa` (shadow of 1 dp), fields `surface-container-high`
    `#e9e6f1`; ink `#1b1b21`, secondary text `#47464f`, hairline `#c8c5d0` (outline-variant); primary `#5359c6`, a muted
    blue-violet (the standard design's blue `#1d6fd8` gives 4.63 on the page but 4.32 on a card and 3.95 on a field, below 4.5 :
    1; this one passes everywhere), white ink; status colours tonal (`#1b6e3a`, `#8a5100`, `#ba1a1a`). Radius 12 (cards, dialogs), `radius-s` 4 (fields,
    badges, callouts); `gap` 16 / 8 / 24; base text 15 px; `h2` 1.25rem, `h3` .875rem sentence case, page title 1.75rem at weight
    500 (`title-weight` is one token for the three levels, so 500 and not the 400 of Material's headline); tracking 0.
    **Night**: page `#1c1b1f`, cards `#26242b`, fields `#312f38`, ink `#e6e1e9`, primary `#b9bdff` with ink `#1c2170`; the status
    colours lightened; shadows stronger (they barely show on a dark surface). Landmark palette: the `metro` hues (white on each
    5.4 : 1 to 7.4 : 1, lighter text variants at night).
    - **Two design-private tokens** (declared only in the three `material` sets, read only by `material.css`): `--sog-outline`
      (`#777680` day, `#938f99` night: the outline of a field or a button, 3.64 to 4.26 : 1 day and 4.16 to 5.41 night, against
      the 1.4 to 1.6 : 1 of `--sog-border`, which stays the hairline of rules and cards) and `--sog-shadow-card` (1 dp).
      `--sog-shadow` / `--sog-shadow-up` carry the second level (3 dp).
  - **Frame rules tokens cannot carry** (all in `material.css`): header on the page surface (not on the card tone), name at
    22 px / 400; every button a pill (radius = half the target, so 22 px for 44 px: "20 px" of the brief was a 40 px button),
    outline colour, primary-colour text, a state layer while pressed (the primary darkens); written with `:where()` so that a
    module's own button rule wins, and so that list rows (`.f-item`) and the Settings thumbnails (`.f-design`) keep their
    shape; fields with radius 4, outline, and on focus the primary colour plus an inner 1 px ring (2 px, the box does not
    move) instead of the focus ring; card shadow, tonal tiles, a discreet border on the sticky bar; tabs underlined by
    3 px of primary under the current one (equal widths, 1 px rule under the row), steps as tonal chips of radius 8 (the
    current one tinted with the primary); the drawer and the rail: on a phone 56 px rows, icon and label, an active
    indicator in a full pill; from 761 px a rail (the `body` column goes from 210 to 88 px, icon above a 12 px label, a 56 × 32
    pill behind the icon, drawn by a pseudo-element); the indicator is the module's colour mixed 24 % into the card tone,
    from the **text variant** of the colour (the fill variants are too dark to show at night: 1.2 : 1 against 1.5 to 1.7 : 1),
    the text and icon keep their ink.
  - **Rules of the other mock-ups deliberately NOT copied** (each exists in two or three of metro / swiss / cupertino; the
    look loses a little, the duplication does not grow; add them to the candidates below):
    1. **Header buttons without frame** (all three): `material` has outlined round icon buttons and a pill sync chip in the
       app bar (Material's "outlined icon button" and "assist chip": legitimate, but busier than a bare icon). Six lines
       would give frameless buttons.
    2. **Card without a visible border** (metro, cupertino): `material` keeps the hairline (`--sog-border`) round the
       card besides its 1 dp shadow (Material's "outlined card" with elevation, 1.5 : 1 against the page).
    3. **`.f-nav` on the page colour** (metro, cupertino): the drawer and the rail stay on the card tone (Material's own
       drawer is a container tone; its rail sits on the surface).
    4. **`h1` margin, line height and `overflow-wrap: anywhere`** (all three): a very long title word could overflow at 28 px
       on a phone; none of the four languages' module names does today (not checked beyond the Pilot's verbs).
    5. Not needed: `.f-pane h1` at 1.6rem (the 1.75rem title is kept in the pane), `h3` and the table header as capitals
       (titles are in sentence case).
  - **Rules written that echo another mock-up** (one other design, or the same declaration with another value; kept in
    `material.css`): header on the page colour (swiss), underlined tabs (swiss), tonal tile background and sticky bar border
    colour (cupertino, same declaration), button border colour (swiss, `--sog-fg`; metro 2 px; cupertino none): **a fourth
    variant of the "button chrome" candidate**, which makes the `--sog-btn-border` token pair more worth having.
  - **Candidates for a token or a primitive, added by this lot** (with the five of the previous entry):
    1. `--sog-radius-btn` / `--sog-radius-field`: today the buttons and fields take `--sog-radius`; `material` needs a pill
       and 4 px, `metro` and `swiss` 0, `cupertino` 10 (one token each would remove the pill rule).
    2. `--sog-outline` and `--sog-shadow-card` promoted to public tokens (the first is the field / button outline the
       "button chrome" and "field chrome" candidates already ask for; the second would let any design lift its cards).
    3. `--sog-head-bg` (swiss, material: header on the page colour) and a header-buttons token (now four designs).
    4. `--sog-nav-width` (210 px today; `material`'s rail takes 88 px by a `body` rule: the grid column is the only thing a
       design had to override to reshape the menu).
    5. A "tonal fill" (`color-mix` of the accent or module colour into a surface: `material` uses it for the current step and
       the active indicator, `cupertino` for the segmented track, `metro` for pressed header buttons).
  - **Contrast (computed on the tokens as the browser resolves them; forced night and system night checked identical, all 61
    tokens)**, WCAG ratios, page / card / field:
    | | Day | Night |
    |---|---|---|
    | Primary as text (`link`, `focus`: the same colour) | 5.53 / 5.16 / 4.72 | 9.61 / 8.61 / 7.39 |
    | White on the primary | 5.81 | 1.78 (not used: night ink is `#1c2170`) |
    | Ink of the primary (`accent-ink`) on it | 5.81 (white) | 7.85 |
    | Ink / secondary text | 16.30 / 15.22 / 13.92 ; 8.85 / 8.27 / 7.56 | 13.31 / 11.91 / 10.23 ; 10.05 / 8.99 / 7.73 |
    | Status colours as text (ok, warn, err) | 5.11 to 6.14 | 7.40 to 10.09 |
    | Outline against surface (non-text, 3 : 1) | 4.26 / 3.98 / 3.64 | 5.41 / 4.84 / 4.16 |
    | Ink on the active step chip | 10.14 | 5.96 |
    | Ink on the drawer / rail indicator, six modules | 10.56 to 10.90 | 6.99 to 7.85 |
    Every text pair passes 4.5 : 1 (the field is the hardest case; a lighter field would let the primary be brighter).
  - **Judgement calls**: base text 15 px, not Material's 16: at 16 px the `+30` / `Now` row of the Fuel module overflows its
    card by 4 px and the page scrolls sideways at 390 px (as `cupertino` does today); the Settings design card shows the new
    thumbnail; the drawer indicator and the tonal chips use `color-mix` (already used by the frame); the sticky bar keeps its
    12 px radius and floats (Material's bottom bar is square); `:where()` on the button rule gives it zero weight, so a
    module's own selector wins, and the notification's close button keeps the frame's rule.
  - **Open points**: the primary (a fleet blue in place of the blue-violet is possible if darkened (`#1d5fb8`: 5.91 / 5.52 / 5.04
    as text, 6.21 with white)); frameless header buttons (candidate 1 above, the most visible gap); the rail's 88 px column against
    the other designs' 210 px (labels wrap at 12 px: "Compte rendu" takes two lines); Roboto is not bundled (a web font
    costs 150 KB for three weights); the dual view was checked at 1280 px with the Map in the pane only.
  - **Checks**: the real Pilot application (`frame/index.html`) on `#fuel`, `#maps`, `#report`, `#flightlog`, `#settings` and
    the phone drawer, 390 and 1280 px, day and night (22 captures; `app_<module>_material_<tone>_<width>.png`): no JavaScript
    error, no horizontal scroll at 390 px, every target at least 44 px (the toast's close button measures 43 × 44 in every
    design, also before this lot). Pixel comparison against the previous commit (`git archive` served on another port):
    `standard`, `metro`, `swiss`, `cupertino` on `#fuel` and the drawer, 390 px, day and night: identical; three captures
    differ by a 2 to 3 px patch at the toast edge, and the same happens between two runs of the unchanged previous commit
    (async loading), so each was repeated three times on both sides: the stable renderings are identical.

- **24 Oct 2026 — Bottom tab bar per design** (frame lot "barre du bas", asked by the relay cloud; user's option A): the phone's
  drawer is gone, so the four mock-ups lose their phone drawer rules and each gets a tab-bar counterpart in its own sheet, tokens
  first. The frame's default (`frame.css`) is the `standard` look, also used by `cabinet` and `field`: `--sog-surface`, top hairline,
  line icons in `--sog-muted`, the selected tab a filled icon on a 56 × 30 pill (`--f-tab-pill`) and its label in `--sog-link`.
  - `metro`: flat blocks (2 px apart) on the page colour, each with a 4 px rule in the colour of its module (the tab's
    `data-landmark` is the first module of its group), the selected block filled with it and its ink; no pill. It keeps the former
    drawer's idea (blocks of the module colours) in one row.
  - `swiss`: page colour, 1 px rule of the text colour on top, labels at 10 px (the capitals and spacing of the first try made
    "Einstellungen" 90 px wide in a 71 px tab: dropped), selected = bold + filled icon + a 2 px signal-red rule under the label.
  - `cupertino`: the iOS bar: surface at 94 % over a blur (88 % let text show through), hairline, 10 px labels, filled icon and
    label in the system blue, no pill. The module-coloured squares of the old drawer have no counterpart (iOS tab bars have none);
    the rail on a screen keeps its coloured icons.
  - `material`: navigation bar of 64 px (`:root[data-design="material"] { --f-tab-h: 64px }`, so `--f-tab-space` follows), 3 dp
    shadow, a 64 × 32 pill in the module colour at 24 % (the rail's `--mat-indicator` formula), filled icon, ink labels.
  - Icons: `frame/lib/icons.js` gets the filled variants of fuel, map, edit, list, settings (`svg(name, { filled: true })`).
  - Rules not needed: none of the mock-ups' phone drawer rules is kept (they had no user any more). `demo_metro.html` shows the bar
    in its phone scenes (the burger button is gone from its header).
  - Open point: `.f-tabbar a` takes the page's `--sog-link` for the selected label; in `metro` the label is the module's ink on
    its block (contrast = the module palette's 5.4 : 1 to 7.4 : 1, white on the colour).

- **24 Oct 2026 — Overlay buttons, group popover, full-screen chip, per design** (frame lot "cadre plein", asked by the relay cloud):
  tokens first, no rule per design. New primitives in `primitives.css` (`.f-overlay`, `.f-ov-col`, `.f-ov-btn`) and `frame.css`
  (`.f-tabpop`, `html.f-full`), all on existing tokens (`--sog-surface`, `--sog-border`, `--sog-fg`, `--sog-accent`, `--sog-radius`,
  `--sog-shadow`): no new token.
  - Overlay button: 44 px, `--sog-surface` at 92 %, hairline, a fixed light shadow (`0 2px 8px #0000002e`: `--sog-shadow` is `none`
    in four designs and a map needs the separation), radius `min(50%, --sog-radius × 22)` = round for `standard`, `cupertino`, `material`,
    square for `cabinet`, `field`, `metro`, `swiss` (radius 0, "angles nuls"). Rules weigh three classes (the designs' `button`
    rules weigh two): cupertino's blue text and material's pill do not reach them.
  - Popover: surface, hairline, `--sog-radius`, `--sog-shadow`, a pointer made of a rotated square; the selected row at 12 % of the
    accent like the "i" pop-up's pressed row. Built on `body`, not in the bar: metro, swiss, cupertino and material style `.f-tabbar a`.
  - Exit chip: an overlay button, hidden outside `html.f-full`.
  - Looked at in the five sheets (metro, swiss, cupertino, material, and standard / cabinet / field) at 390 px: header
    name · i · ⚙ in each (metro's coloured band, swiss's 2 px rule, cupertino's blue glyphs, material's pill-bordered buttons),
    popover above each bar, overlay buttons over a map-coloured box.
  - The sheet's default height is 30 % on a phone (relay: "maximiser l'espace alloué à la carte"), the table of § 4 follows.

- **28 Oct 2026 — Skin tokens (Aqua, lot 1a)** (asked by the user: an Aqua design for computers; condition 1 of the
  ergonomics session: no fifth copy of the rules the mock-ups repeat). Before `aqua.css` exists, the rules Aqua needs to
  change read optional tokens, with today's values as fallbacks (`var(--sog-btn-bg, var(--sog-surface))`…): buttons
  (background, ink, border, shadow, text shadow), the primary button and with it the selected tab or step and the rail's
  current verb, fields (shadow), cards (background, border, shadow), the sticky bar (background, radius), the header
  (background, bottom border, shadow, text shadow of the name), the rail (background, right border). Shadows have no fallback: an unset
  `var()` makes the property `unset` (no shadow; the text shadow inherited as before). Fixup asked by the ergonomics session: the shadows
  now say `var(--sog-…-shadow, none)` (intention written; same drawing: 128 screenshots, the 8 designs, identical).
  - Measured: 112 screenshots (7 designs × 390 / 1280 × day / night × fuel, settings, flightlog, maps) identical to the
    pixel before and after. Material at 1280 differed by 1 to 2 levels in the very first run only: a second run of the
    unchanged code gave the same pixels as the new one (first-run noise of the 1 dp shadows).
  - Not promoted, because Aqua does not need them: the header's icon buttons without a frame (metro, swiss, cupertino), `h3`
    as small capitals, the table header, the outlined buttons, the nav on the page colour (§ 10.3 point 13 of
    V3_SPECIFICATION stays open for them).
  - No `url()` in a token: Chrome resolves a relative address in a custom property against the sheet that uses it
    (measured: declared in `a/decl.css` as `b/t.webp`, used in `a/b/use.css`, fetched `a/b/b/t.webp`), Firefox against the
    sheet that declares it. Textures stay in the design's own sheet, on elements no other design styles.

- **28 Oct 2026 — Aqua, a design for computers** (user: "une version skeuomorphe (aqua), pour la version ordinateur
  uniquement"; plan challenged by the ergonomics session, five conditions accepted):
  - User's choices: Aqua is retained beside metro, swiss, cupertino and material; textures on the frame's chrome only for now
    (objects in the modules: later); "computer" excludes phones and tablets; nothing skeuomorphic on a phone, not even a flat
    Aqua.
  - Ergonomics' conditions: (1) no fifth copy of the mock-ups' rules: the skin tokens first (lot 1a), `aqua.css` holds tokens
    and textures only; (2) "computer" decided once by the frame (`html.f-desk`, frame lot `e610e4c1f`), never by a media
    query of the design; (3) no silent fallback: the saved choice stays `aqua`, `design().applied` says what is drawn, and
    the Design card says it (settings session's line); (4) images never in the shell nor precached, zero byte more on a phone;
    (5) branch `v3-aqua`, reviewed before it reaches `v3`.
  - Tokens (`tokens.css`, three blocks like the others): ink `#1c2733` on surface `#f6f9fc` 14.3 : 1, muted 6.4, link 6.4, ok
    4.9, warn 5.2, err 5.7; white on the accent `#1a6acb` 5.3. Night: text 11.4, muted 6.9, link 7.1, dark ink on the accent
    `#4a97f2` 6.3. Lucida Grande, Aqua's own face, with Segoe UI behind it; radius 8; the sticky bar square
    (`--sog-bar-radius: 0`: bars stay square in the textured designs).
  - Textures by pseudo-elements: the header is a stacking context (z-index 5), so its `::before` at `z-index: -1` lies
    between its background and its buttons; the rail is not, so its background is made transparent (`--sog-nav-bg`) and its
    `::before` carries colour and metal. The panel is `body::before`, fixed under the header, `z-index: -2`.
  - Panels: V2's Aqua panels (`shared/deco/aqua/clair/` by day, `panels/` at night), landscape, copied under the module's
    name (`frame/design/aqua/day|night/<module>.webp`), 7 × 2 = 876 KB in all, one fetched per module shown. The URL is in a
    property declared and read in `aqua.css` (`--aq-panel`), so it resolves the same everywhere.
  - Tests: H5 (computer: Aqua offered and applied, metal fetched, header name ≥ 4.5 day and night, page text over the panel ≥
    4.5 at the worst pixel, the text made transparent and its boxes shot), H6 (phone: not offered, `standard` applied, the
    choice kept, no request under `frame/design/aqua/` within 6 s).

## 12 November 2026 — the selected tab is never without an icon (SOG-0284)

The bottom bar hides the line icon of the selected tab to show the filled one on the pill. An icon with no filled variant (`database`, `plane`, `layers`, `globe`, `target`…) left the pill empty. Decision: the rule is by the markup, not by a list — the line icon is hidden on the selected tab only when the pill carries a filled twin (`.f-tab-ico:has(.f-icon[data-filled])`); otherwise it stays. The filled variants of `database` and `plane` are drawn (three stacked discs, the plane's solid silhouette). Noreg A175 selects every tab of every application and checks one visible icon in the pill.

## 12 November 2026 — the title icon is the design's ink in Swiss and Metro (SOG-0276)

The user: « l'avion (pilote) rouge, parce que rouge comme couleur de contraste. idem pour les contrastes sur metro. » Read on the real screens (captures `A166_*`):
- **Swiss**: the Pilot application's tint is `--sog-accent`, which in Swiss is its **red signal** (`#e30613`): the plane at the left of « PILOTE » read as an error, like Maintenance's (which is `--sog-err`). The design's grammar says the module colour has a single use (the rule of the current verb) and the red is the signal of the primary action: the pictogram is **ink** (`--sog-fg`: black by day, light by night).
- **Metro**: the header band is filled with the module colour (`--sog-module`); the plane took the application's tint (the same blue): **blue on blue, it vanished**. It is the band's ink now (`--sog-module-ink`, white).
- **How**: by the tokens only, no hue written. The application's tint is no longer the icon's `color` (inline) but the custom property `--f-app-tint` on the icon; `frame.css` gives `.f-app-ico` `color: var(--f-app-tint)` (so the other designs are unchanged) and each design may say its own ink for the title icon (`swiss.css`, `metro.css`: `.f-head .f-app-ico`). **The icon of the browser tab** (Company and Maintenance, `tintIcon`) reads `--f-app-tint`, not the icon's computed colour: it keeps the application's tint (green, red) whatever ink the design gives the title icon.
- **What else was read** (the file asks for « everything that takes the contrast token where the accent is expected »): in Swiss the links and the primary buttons are red by the design's grammar (« rouge signal »), the current verb's rule and the filter bars are the module colour: a mixed palette by design, left; in Metro the whole band is the module colour with white ink, the current verb a filled block of the module colour: consistent. Nothing else changed.
- Noreg A166 (Swiss, Metro, Standard: contrast ≥ 3:1 with the header; Swiss = ink, neither the accent nor the error colour; Metro = the band's ink; Standard = the accent, unchanged; the tint stays a token on the icon), red before. Captures `A166_swiss_day_delivered.png`, `A166_metro_day_delivered.png`, `A166_standard_night_delivered.png`.

## 13 November 2026 — a token for the panels that float (SOG-0299, proposed by BUGS SOG)

Swiss draws `.f-card` as a rule (transparent, a line on top): right on a page, wrong for a panel over a map, which showed the map through. BUGS SOG corrected the Map's own panels and asked for a token so that modules do not each repeat the rule. Decision: `primitives.css` gives `.f-card.f-float` (a module writes the class next to `f-card`) the background `--sog-float-bg` (default `--sog-surface`) and the border `--sog-float-border` (default a full `1px solid --sog-border`), with a selector more specific than the designs' `[data-design] .f-card` rules; a design may set the two tokens, none has to. The page look of a card is untouched. The Map can swap its own rule (`modules/maps/style.js`) for the class when its owner wishes; nothing changes for it meanwhile. Noreg A178 (a floating card is opaque with four borders in the five designs, day and night; in Swiss the plain card keeps its rule; red before).

## 13 November 2026 — the two-column breakpoint is 850 px, not 900: nothing is lost as the window grows (SOG-0331)
The user, on SOG-0287: « attention au clignottement de la colonne de droite (3 screenshots) au moment où le rail s'élargit ». **Read, not an animation** (there is no hover or transition on the bar): the left bar changes tier by media query (SOG-0274: the 56 px rail from 761 to 1099 px, the whole 210 px bar from 1100 px) and takes 154 px at once; the Missions sheet is two columns by `@container (min-width: 900px)`, so a module that had 1 010 px at 1 095 px had 858 px at 1 100 px and went back to one column, and only passed 900 px again at about 1 142 px — the right column (« Description ») disappeared and came back as the window grew. **Decision (the ergonomist, option a)**: the bar does not move (no counter-order to SOG-0274); the breakpoint of the sheet (`.ms-sheet`, `.ms-edgrid`, `.ms-evrow`, `.ms-edteam` in `modules/missions/module.js`, a one-line exception in Features SOG's file) **and the frame's own `.f-cols` primitive** pass from 900 to **850 px**, the standard the integration guide gives (`frame/design/INTEGRATION.md`). Read at 940 px (852 px for the module) and 1 100 px (858 px): two columns, the right one 446 and 452 px wide, readable. **The rule, generic** (noreg A191): for every `@container (min-width: N)` the loaded styles use, once the module is N px wide it stays at least N px wide as the window grows. **Not touched, said to the ergonomist**: the Fuel (`modules/fuel/module.js:2125`) and Flight log (`modules/flightlog/module.js:305`) modules also use `min-width: 900px`: in Pilot, from 1 100 px, they lose it the same way (A191 reads Company › Missions only).

## 13 November 2026 — the rail's icons are centred in their box in Metro and Swiss (SOG-0334)
The user, Metro: « les icônes actives non centrées. peut-être même les inactives. du moins, un peu plus à gauche ». **Measured** (Company, the rail at 900 px, a 43 px box, 20 px icons, active and inactive alike): in **Metro** the centre of the icon sat **9 px to the right** of the centre of its box (the 8 px rule of the module colour is a left border and `padding-left: 10px` with nothing on the right, over the rail's `padding: 0` of `frame.css`); in **Swiss** **6 px** (a 4 px border and `padding-left: 8px`); standard, cabinet, field, cupertino and material: 0 px. At 1 280 px (the whole bar, icon then label) nothing is changed. **Decision**: in the rail tier (761 to 1099 px) `metro.css` and `swiss.css` give the entry a padding equal to its left border on the other side (`padding: 0 8px 0 0`, `0 4px 0 0`): the icon is centred in the whole box, rule included (Metro: 3.5 px from the rule, 11.5 px from the right edge). If the user prefers it centred in the area right of the rule (5 px from the box centre in Metro), it is `padding: 0` — said to the ergonomist. Noreg A195 (the centre of each icon within 1 px of the centre of its box, the current entry and the others, in the eight designs; red before: Metro 9 px, Swiss 6 px).

- **4 Dec 2026 — Values written by hand in the modules (SOG-0117, lot 0)** (ergonomist's yes, relayed): survey of `581493cf6`
  in `docs/technique/RELEVE_SOG-0117.md` (kept out of the tree). The criterion is "no change on screen", so only a token whose
  value is the same in every design may replace a value: `--sog-gap` and `--sog-radius` vary by design and are left out
  (B2 postponed, B4 a separate, visible lot).
  - New tokens, each the expression the modules wrote: `--sog-accent-wash`, `--sog-accent-tint`, `--sog-shadow-float` (also
    read by `.f-ov-btn`, which wrote the same shadow), `--sog-row-on-bg`, `--sog-row-on-mark`. They are set on `:root` **and**
    on `[data-design]`: a derived custom property is computed where it is declared, so on `:root` alone a thumbnail carrying
    its own design would get the page's accent.
  - New primitives `.f-ellip`, `.f-bare`: the three declarations the modules copied; what varies stays with the module.
  - **Not done, A10 (the link button)**: a primitive in `primitives.css` loses to the designs' own button rules (cupertino
    `[data-design] :is(button, .f-btn)` weighs two classes and comes later), where the module's rule `[data-module] .x` wins
    today by coming last. Moving it would change cupertino, metro and swiss. It stays in the modules.
  - Measured (a probe, not a case): the computed value of each new or reused token (`--sog-touch`, `--sog-size-s`,
    `--sog-size-xs` too) against the value by hand, on the page and on a block of another design, 8 designs × day / night.

## 24 December 2026 — « A box that scrolls says so »: `.f-scroll-hint` and `.f-snap-y` (case K3058)

- **Why.** The ergonomist's rule for the sheet of the Map: « un contenu qui ne s'atteint que par un glisser que rien n'annonce n'est pas atteignable » (the notes box shows 65 px of 227 with no sign). The sign is a primitive of the design system, not a rule of one module.
- **What.** `.f-scroll-hint` = `overflow-y: auto` + the scroll shadows in CSS alone: two covers of the real background colour (`background-attachment: local`) over two shadows (`scroll`): the top shadow shows only when there is content above, the bottom one only when there is content below, none when everything fits. `--f-hint-bg` (default `--sog-surface`): the REAL background of the box, to set where the box does not sit on the surface colour; `--f-hint-ink`: the shadow (the foreground at 28 %: darker by day, lighter by night, read in both). `.f-snap-y`: `scroll-snap-type: y proximity` and `scroll-snap-align: start` on the children, so a box stops on a whole line when it is near, never in the middle of a button when it can be avoided.
- **Not done here.** The use on `.mp-notes`, the sign button, the height of the expanded position and the reserved band of the cursor line belong to the Map module (Features); the gesture case of the sheet at the two heights is mine and comes next.

- **24 Dec 2026 — A disabled and a read-only field, ONE common rule** (the ergonomist: sheet of three screens and eight designs, day and night, then YES with two touch-ups; case K3052).
  - `disabled`: `opacity: .55` (the same as a disabled button) and the ORDINARY ink (`color` and `-webkit-text-fill-color` for Safari, which grays a disabled field by itself); `cursor: not-allowed`; the label that wraps it is muted (`label:has(> :disabled)`; without `:has` only the field dims). Checkboxes and radios: the .55 alone.
  - `readonly`: the value is to be read and copied, so ink, opacity and font stay; the field flattens: dashed border and a 6 % tint of the ink on the design's OWN background (no colour, no token of its own; a first version with a background taken from `--sog-bg` was dropped on the sheet: in night, cupertino and metro drew the read-only field darker, so more « active », than the active one).
  - Measured (a probe on the computed styles, then K3052): the value of a disabled field reads between 3.5:1 (cabinet, day) and 5.5:1 on its own background in the eight designs, day and night; a first version stacked the muted ink of the label (inherited by the field) under the .55: 2.0 to 5.0:1 (under 3:1 in six of the sixteen), hence the ink given back to the field itself. The rule touches neither font family, letter spacing nor size (aqua read-only compared with the active field: identical).
  - The two local rules that did the same by hand (`modules/missions/editor_view.js` `.ms-plform input[readonly]`, `shared/pilot_profile.js` `opacity: .75`) go in the SAME train, by their owners.

## 24 December 2026 — The icon `note` (case K3054)

- **Why.** The Notes button of the Map sheet needed a sign that no other button of that screen carries: `clipboard` (reopen the mission window) and `list` (the search of the ground ways) are taken, `file-text` is a twin of `clipboard` at the real size of the button (28 px, sign 18 px), `bookmark` reads « favourite », `edit` « modify », `alert` is a warning, `pin` a place.
- **What.** `note` in `frame/lib/icons.js`: a speech bubble with two lines on the 24 grid, 18 wide by 15 tall (the upright sheets are 0.8): another silhouette, not a twin.
- **Condition (the ergonomist).** `note` serves ONLY the remarks of the suite to the pilot until a second use is shown to him (no « comment », no « report » with the same sign). The dot of the frame must not eat the corner of the bubble: judged on the captures of the real page; if it does, the drawing moves inside the button, the dot of the frame does not change.

## 1 January 2027 — The V2 dressing on the computer designs (buttons, frames, missions panels; cases H9, H10)

- **Why.** The user, 1 Jan 2027: « On avait, en V2, un look'n'feel qu'on n'a plus du tout en v3 […] J'aimerai qu'on puisse retrouver, dans certains skins, une partie de ces fonctionnalités », computers only, « en réutilisant si possible les designs existants ». The ergonomist sets the rules: same DOM, tokens first, no V2 rule copied, the effect and not the sheet.
- **What.**
  - Eight optional tokens, read in `primitives.css` by `:where()` rules: hover and press of a button, a rail under `.f-tabs`, a short rule under a card title.
  - The flight log's stitch and corner screws are layers of its card background, at the ergonomist's request (1 Jan 2027). An `outline` is kept for focus, and `::before` / `::after` on a card may belong to a module.
  - `button.f-danger` keeps the red of `frame.css` under a relief veil that only darkens. V3 has no « quiet » button class, so nothing is dressed for it.
  - Only `aqua` and `flightlog` set them. The five other designs stay as they are, proven by H9 on standard.
  - The panels of `missions` and `cpco` come from the V2 panel `panel-ops-t`.
- **Judgement calls (contestable).**
  - The Coordination week's day row (`.cw-dow.f-tabs`) gets the rail too: it is a group of tabs.
  - Aqua has no stitch. In V2, Aqua's blocks were glass, never leather.
  - Module → panel: missions and cpco share `panel-ops-t` (the ergonomist named panel-ops; report keeps its `-w` variant).
- **Not done here.**
  - The stitched page frame of V2, around the whole page (a hook on the frame's page container would be needed; not asked).
  - The black design, the mission book and the registry sheets. These wait for the ergonomist's answer to the inventory.

## 1 January 2027 — « Noir » (`black`): V2's « outil sombre » palette as a design (cases H11, H12)

- **Why.** The user's « style noir (pas nuit) » for the missions. The ergonomist: a design of its own, key `black`, offered to the whole suite. I found it on evidence in V2's « outil sombre » palette (`shared/repository_nav.css:919-934`, `<html data-tool="dark">` on the flight-order pages). Tactique (navy blue, cyan, Orbitron) is the other candidate: the user will choose on the side-by-side captures.
- **What.**
  - Tokens only, in `tokens.css`: no file of its own, no image, nothing to precache.
  - Skin tokens under `html.f-desk`: flat dark buttons, cards with a fine border, a rail under the tabs, an accent rule under titles.
  - Night is another state: dimmed ink, amber accent, deeper backgrounds.
- **Judgement calls (contestable).**
  - Radius 2 px rather than 0: the flight-order pages had square corners, but the header keeps its design's rounding.
  - Inter if the machine has it, otherwise Segoe UI. No font file shipped.
  - The map and procedure colours are the night ones by day, because the page is dark.
- **Outside this folder (Frame's).** Four lines: `DESIGNS` in `frame/app.js`, the two lists in `frame/index.html`, the list in `frame/help/signaler.js`, and `themeOf().dark` for `black` in `frame/lib/theme.js`. Without the last one, the Map draws dark ink on the dark page (seen on a probe). The diff is in the notes, `noir_frame_lines.diff`.

## 1 January 2027 — The missions dressing (reader, registry, workshop; case H13) and what is left to the module (path c)

- **What.**
  - The envelope of the reader is V2's sealed fold, in its top 58 %. The label sits under it on a paper band.
  - By day the pages are V2's mission page, and the registry and the workshop are V2's sheet of paper, under a veil that keeps the text at 4.5:1.
  - At night there is no light paper.
  - The images are the ones the ergonomist named: `pli-sealed`, `mission-page`, `sheet-paper`, the same LFS objects as on develop.
- **Judgement calls (contestable).**
  - No light paper at night. The design's night ink is light, and a page of paper would have needed its own ink: another rule, not a background.
  - The drawn seal and flap of the module are hidden (`visibility`) where the image carries its own.
  - No opening animation. The reader replaces the envelope by the pages in one render, with no state left on an element to animate. An animation would need a hook.
- **Path c, not done: hooks to ask the missions module owners for (Création de missions, Affectation).**
  - **The book on a double page**: a container around the two `.rd-page` (`modules/missions/reader_view.js`, the `.rd-pages` box) carrying `data-spread` and the page parity. Without it, the spine and the curve of two pages cannot be drawn as one object.
  - **Dog-eared corners and the turning leaf**: an element per corner (`.rd-corner[data-dir]`) in each `.rd-page`, and a `data-turning="next|prev"` attribute set during the turn (same file, the functions that turn the page, `SWIPE`). A CSS animation of at most 300 ms would then read it, with `prefers-reduced-motion` respected.
  - **The bookmark toward the annexes**: an element (`.rd-mark`) in the reader's top bar (`.rd-top`), tied to the annexes page.
  - **The opening of the fold**: a state attribute on `.rd-envwrap` (`data-opening`) kept for 300 ms before the pages replace it (`reader_view.js`, the `[data-rd-open]` handler). This must never delay the gesture: the pages are rendered at once, and the attribute only dresses the way out.
  - **The « CONFIDENTIEL » stamp of V2 Tactique on the mission** (added 1 Jan 2027, Tactique): the word is not in the reader's DOM, and a word in an image or in CSS `content` is not allowed. The hook is an element carrying the classification of the order, e.g. `.rd-class[data-level]` in `.rd-env` and on the first `.rd-page` (`modules/missions/reader_view.js`), with its text from the module's TX. The design would then dress it as a stamp.
  - **The clip and string of the registry, the pieces laid on it**: a container around the registry table (`modules/missions/module.js`, `.ms-regwrap`) with a child per piece (`.ms-regdeco`), or a `data-sheet-kind` to hang pseudo-elements on. The module's `::before` / `::after` on `.ms-regwrap` are free today, but unowned pseudo-elements could be taken later by the module.

## 1 January 2027 — The missions dressing, corrected after the ergonomist's reading

- **Envelope.** It is the same size in both designs: 270 px wide, the whole image at the top of the box. The label is a band as wide as the fold and glued under it. In Aqua it used to cover the lower half of the image, and in the logbook design it was wider than the image.
- **Pager.** The ‹ › glyph at text size was lost on its plate. It is now larger and bold: active 12.2:1, inactive 3.3:1, still readable as inactive.
- **Stitch and screws: on every card or on none.** The registry lost them because its paper background was a shorthand that replaced `--sog-card-bg`. The stitch is now a token of its own (`--fl-stitch`) laid over the paper. The 5 px dots read as a rendering defect, so the screws are now 12 px brass heads with a slot. Aqua has neither, on any card.
- **Book spine (path b, no hook).** It is an inner shadow on the edges where two `.rd-page` touch (`:has(+ .rd-page)` and `+`). It holds on the odd last page, shown alone with no shadow. A narrow window leaves the computer design, so the standard design applies there. It is kept.

## 1 January 2027 — The frame (step 4): wood, leather, riveted steel, engraved plates

- **What.** The V2 matter around the content, taken from `shared/designs_skeuo.css` on develop (Cabinet and the flight log).
  - Wood for the page frame, navy leather for the rail.
  - The riveted steel frame of the blocks (`frame.webp`, one `border-image`, like the V2).
  - The brushed-aluminium title plate with its plane.
- **Images.** Four of them, all existing LFS objects (checked oid by oid) and all named in CREDITS.md: `textures/wood.webp`, `textures/leather-navy.webp`, `deco/flightlog/frame.webp`, `deco/flightlog/plane-plaque.webp`. The aluminium is the `brushed.webp` the design already had.
- **Judgement calls (contestable).**
  - Only the top-level cards of the view get the frame. A card inside a card would stack two frames.
  - The frame image is sliced at 24 px, its metal only. At 36 px, like the V2, its paper showed as a light strip inside the frame at night.
  - The leather rail gets light ink, and its current entry becomes the brass plate. The day's navy primary would vanish on navy leather.
  - Focus on the rail is the design's brass `#c9a24a`, from its night tokens, because `#8a6526` read at 1.5:1 on the leather. The focus ring itself is unchanged.
  - Aqua gets a page frame only. Its V2 cards were glass, so there is nothing to rivet.
- **Left out (the ergonomist).**
  - The « République française / Ministère / Marianne / tampon » header of the registry: text in an image, and the look of a state document.
  - The « FLIGHT PLAN » clip: text in the image, and it needs a hook.
  - The per-card illustrations of Aqua: the module panel is enough for this lot.

## 1 January 2027 — Tactique: V2's navy and cyan design, for computers (cases H15, H16)

- **What.**
  - Design `tactique`, computers only, same DOM. Base tokens in `tokens.css`, material in the new `tactique.css`: outlined
    glass buttons, filled cyan primary, square cards with cyan corner brackets, dark header rows in tables, a light rule
    under card titles, a dimmer night.
  - Orbitron on card titles and module page titles only (the repository already ships the OFL file). No image.
  - The user chose it on 1 January 2027 as his « style noir » for the missions.
- **Judgement calls (contestable).**
  - The brackets are eight background layers (14 px arms, 2 px), so no outline and no pseudo-element is taken from a module.
  - Card titles means `.f-card > h2`: a title wrapped in a row (the Route card of Fuel) and the `h2` outside a card (the
    missions in flight and assigned) keep the text font.
  - Page title means `.f-view h1:not(.f-sr)`, which also covers a level-one heading of a help page.
  - The header and dark bands use a gradient over a plain colour, so that a contrast measure reads a real background.
  - The status colours are lighter than Noir's (`#4ade80`, `#fbbf24`, `#f87171`) to stay readable on navy.
- **Other people's lines (listed, not written here).**
  - Frame: `DESIGNS` (`frame/app.js`), the two lists in `frame/index.html`, `frame/help/signaler.js`,
    `DARK_DESIGNS` (`frame/lib/theme.js`), the `@import` in `frame/frame.css`, and `design/tactique.css` in the shell list
    of `frame/sw.js`. The five-file diff is in the notes, `tactique_frame_lines.diff` (without `sw.js`).
  - `tools/regen/signalement.py` (`DESIGNS`) must list `tactique` before `signaler.js` does, because case K262 compares
    the two lists.
  - When `black` is removed, a stored `black` should be read as `tactique`.

## 1 January 2027 — « Noir » = Tactique: `black` removed; the mission folder; one list of titles

- **The user**, on « style noir (pas nuit) » for the missions: « Tactique. » So Noir is Tactique.
- **`black` removed** from this folder: its token blocks in `tokens.css`, cases H11 and H12 (nothing H15 / H16 lack). The
  entry above stays as history. Frame removes `black` from its lists and reads a stored `black` as `tactique`.
- **The mission envelope and pages** (the ergonomist). They are beige paper with dark ink, drawn with gradients. The envelope was first drawn as a tabbed folder. It is now a kraft envelope, with the module's triangular flap, because the module's button and sentence say « enveloppe », and that word is the module's. The
  paper's inks are local `--tq-paper-*` tokens; inside a page the design tokens are redefined from them, so that any text,
  link, status or focus ring of the module reads on paper. At night the paper is muted (`#ada082` to `#b9ad8e`), not
  removed; every ink stays at 4.5:1 or more.
- **One list of block titles** in `tactique.css`. Record titles are data and keep the text font. The list names module
  classes (`.fu-rstitle`, `.ms-asshead`, `.ms-assign`, `.cp-in`): a module renaming one loses only the title font.
- **Font.** Without the font (a package that does not ship `shared/fonts`), the titles fall back to the text font and
  nothing breaks. The font is not in the shell list of `frame/sw.js`.
- **Other people's lines.** Case A409 and K2742 (`tests/v3/cases/frame.py`) still name `black`; K2742 expects the dark
  designs to be `['black']` and turns red with Frame's lines until it says `tactique`. `tools/regen/signalement.py` lists
  neither; it must list `tactique` (a stored report naming `black` is its owner's call).

## 2 January 2027 — Flight log: no brushed aluminium (lot A1)

- **The user**: « Bien pour les deux nouveaux skeuomorphes, sauf l'alu brossé en titre pour flightlog. », then « L'ancien flightlog
  n'avait pas d'alu brossé ».
- **What the V2 had** (`shared/designs_skeuo.css` on develop). Header: navy leather darkened by the theme's band, cream ink, brass
  stitch, navy buttons rimmed with brass. Rail: navy leather. But the **title plate of a block** was brushed aluminium
  (`--sk-plate-bg`, since 26 Sep 2026), and so was the segmented choice. Cabinet, its base design, had brass plates.
- **Done.** The header is the V2's leather. The title plates are brass, Cabinet's: « en titre » may mean the band or the plates, and his
  second sentence excludes the material altogether. The plates are the user's to choose:
  the mock-ups (`maquette/`) show brass and the V2's aluminium, and `brushed.webp` stays in the folder until then, read by no screen.
  `brass.webp` is an existing LFS object.
- **Kept.** The riveted frame of the cards: it is cast steel, not brushed, and it is the V2's image.
- **Checks**: H7 (leather in the header, brass plate, no `brushed` request), H14 (plate contrast and weight).
