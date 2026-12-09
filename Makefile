.PHONY: bench test build clean audit verify corpus ask coverage-check serve pages eval workflow-check

build:
	python3 -m bench.build_items

test:
	python3 -m unittest discover -s bench/tests -t . -v
	python3 -m unittest discover -s tests -t . -v

corpus:
	python3 scripts/fetch_ecfr.py --defaults
	python3 scripts/fetch_usc.py --defaults

coverage-check:
	python3 -m bench.coverage_eval

workflow-check:
	python3 -m bench.workflow_eval

eval:
	python3 -m bench.engine_eval

holdout:
	python3 -m bench.element_holdout --split final

serve:
	.venv/bin/uvicorn simba.api:app --reload --port 8000

# Rebuild the static site served by GitHub Pages from /docs.
pages:
	python3 scripts/build_pages.py
	rm -rf docs/engine
	cp web/index.html web/app.js web/manifest.webmanifest web/sw.js web/.nojekyll docs/
	rm -rf docs/icons && cp -R web/icons docs/icons
	cp -R web/engine docs/engine
	@echo "docs/ site rebuilt - commit and push"

ask:
	@echo 'python3 -m simba ask "When must we pay final wages at discharge?" --state CA --employees 40'

bench: build test coverage-check
	python3 -m bench.run --provider gold_oracle
	python3 -m bench.run --provider baseline_refuse

audit:
	python3 scripts/audit.py

verify:
	python3 -m bench.verify_citations

coverage:
	python3 -m bench.coverage

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -f bench/results/*.json bench/results/*.md
