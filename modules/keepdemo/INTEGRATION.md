# keepdemo — INTEGRATION

- **Frame:** loaded like any module (`modules/keepdemo/module.js`, `meta.js` with `keepAlive: true`); only in the development list of the menu (frame/app.js, `sogFrame:dev = 1`).
- **Contract used:** `ctx.live.watch`, `ctx.signal`, `suspend()` and `resume(ctx, { query, changed, away })` of frame/INTEGRATION.md § 6.3 — nothing else.
- **Other modules:** none. No module reads it, none is read by it; it publishes no address key and consumes none.
- **Documents:** the screen is listed by the Signaler screen (`SCREENS` in frame/help/signaler.js and in tools/regen/signalement.py) because every module is a screen the
  report verb knows (case K262).
- **Tests:** A475 (a kept page: nothing delivered while suspended, the draft survives), A476 (a kept pane).
