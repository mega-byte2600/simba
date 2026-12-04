.PHONY: bench test build clean audit

build:
	python3 -m bench.build_items

test:
	python3 -m unittest discover -s bench/tests -t . -v

bench: build test
	python3 -m bench.run --provider gold_oracle
	python3 -m bench.run --provider baseline_refuse

audit:
	@python3 - <<'PY'
import pathlib, re, sys
pat = re.compile(r"(sk-[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
hits = []
for p in pathlib.Path(".").rglob("*"):
    if ".git" in p.parts or not p.is_file() or p.suffix in {".pyc", ".png", ".jpg", ".gz", ".zip"}:
        continue
    try:
        t = p.read_text(errors="ignore")
    except Exception:
        continue
    for i, line in enumerate(t.splitlines(), 1):
        if pat.search(line):
            hits.append(f"{p}:{i}")
print("credential-like strings:", len(hits))
for h in hits[:20]:
    print(" ", h)
sys.exit(1 if hits else 0)
PY

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -f bench/results/*.json bench/results/*.md
