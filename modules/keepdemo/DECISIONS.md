# keepdemo — DECISIONS

- **9 December 2026 (V3 Frame, SOG-0874):** a separate example module instead of making `hello` kept. `hello` is the plain example that frame/INTEGRATION.md § 9.2 says is never
  changed, and cases A263, A264 and A313 rely on it being unmounted when the pilot leaves; making it `keepAlive` broke them. `keepdemo` carries the kept-page behaviour alone.
- **10 December 2026:** its three documents are written because case I6 asks for them of every module except `hello`; they are short on purpose.
