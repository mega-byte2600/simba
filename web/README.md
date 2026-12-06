# Simba — browser demo

The Simba employment-law engine, compiled to static files and run client-side
with Pyodide. No server, no account, no data leaves the browser.

- `index.html`, `app.js` — the interface.
- `engine/simba/*.py` — the engine (contracts, authority store, BM25, verifier,
  action policy, coverage rules), copied from the private source repository.
- `engine/data/authorities/*.jsonl` — the corpus: 10 federal regulations (eCFR),
  8 U.S. Code sections (GPO), Cal. Lab. Code § 201, N.Y. Lab. Law § 191.

Every displayed quote is checked verbatim against the stored authority text by
the same verifier the CLI and API use. This is a demo, not legal advice.
