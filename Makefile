.PHONY: run test setup report

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt
	cd web && npm ci && npm run build
run:
	PATH="$$PWD/.venv/bin:$$PATH" .venv/bin/python -m uvicorn pulse.api:app --port 8010
test:
	PATH="$$PWD/.venv/bin:$$PATH" .venv/bin/python -m pytest -q
report:
	PATH="$$PWD/.venv/bin:$$PATH" .venv/bin/python -m pulse.study
