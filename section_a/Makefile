.PHONY: data eval test
data:
	python scripts/generate_data.py
eval: data
	python -m app.eval
test: data
	pytest -q tests
