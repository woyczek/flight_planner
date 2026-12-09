# keepdemo — SPEC

The **example page for the kept-page mechanism** (`meta.keepAlive`, frame/INTEGRATION.md § 6.3; SOG-0874, cases A475 and A476). It exists for the tests and as the
smallest working example for a module author; it is reachable only when the development flag is on (`localStorage sogFrame:dev = 1`: the menu then shows it next to `hello`).

## What it does

- Declares `keepAlive: true`: the frame keeps its DOM when the pilot leaves it (`suspend()`), and puts it back with `resume(ctx, { query, changed, away })`.
- Shows a note field (a draft that must survive a round trip), a live counter fed by `ctx.live.watch` (to see that nothing is delivered while suspended) and its own state
  in `host.dataset.kept` (`suspended` / `resumed`), which the cases read.
- Holds nothing heavy: no map, no WebGL, no timer outside the frame's own.

## What it is not

A real module: it has no data, no help, no tutorial and no entry in any application's menu outside the development list. It is never changed to suit a feature; a module
that needs kept pages copies its `suspend()` / `resume()` shape.
