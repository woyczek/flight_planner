# keepmap — INTEGRATION

- **Frame:** a module like any other (`module.js`, `meta.js` with `fixed: true` and `keepAlive: true`), in the development list of the menu only (frame/app.js, `sogFrame:dev = 1`).
- **Contract used:** `ctx.overlay.button` (§ 9.3) and `suspend()` / `resume()` (§ 6.3); no data, no other module.
- **Documents:** listed by the Signaler screen (`SCREENS`, case K262). **Test:** A480.
