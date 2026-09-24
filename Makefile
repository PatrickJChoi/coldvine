# Use the project virtualenv (.venv) if it exists, otherwise python3. Override with: make PY=...
PY ?= $(firstword $(wildcard .venv/bin/python .venv/Scripts/python.exe) python3)
export PYTHONPATH := src

.PHONY: install test demo search meta climate
install: ; $(PY) -m pip install -r requirements-lock.txt
test:    ; $(PY) -m pytest -q
demo:
	$(PY) examples/make_demo_data.py
	$(PY) -m vitigaps.meta --config examples/demo_config.yaml
	$(PY) -m vitigaps.climate --config examples/demo_config.yaml
search:  ; $(PY) -m vitigaps.openalex --config config.yaml
meta:    ; $(PY) -m vitigaps.meta --config config.yaml
climate: ; $(PY) -m vitigaps.climate --config config.yaml
