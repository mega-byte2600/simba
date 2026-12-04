.PHONY: bench test build clean

build:
	python3 -m bench.build_items

test:
	python3 -m unittest discover -s bench/tests -t . -v

bench: build test
	python3 -m bench.run --provider gold_oracle
	python3 -m bench.run --provider baseline_refuse

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -f bench/results/*.json bench/results/*.md
