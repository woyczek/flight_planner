# keepmap — SPEC

The **example of a kept FIXED view** (`meta.fixed` and `meta.keepAlive`, frame/INTEGRATION.md § 6.3 and § 9.3; SOG-0874, case A480): one block that takes the place of a map and one
button in the overlay layer (`ctx.overlay`). It exists for the tests of the kept pages (the layer and its button come back with the page), reachable only with the development flag
(`localStorage sogFrame:dev = 1`). It reads and writes no data.
