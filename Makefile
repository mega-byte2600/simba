.PHONY: bench test build clean audit verify corpus ask coverage-check serve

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

serve:
	.venv/bin/uvicorn simba.api:app --reload --port 8000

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
