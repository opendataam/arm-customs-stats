VENV ?= .venv
PY ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_customs_stats

.PHONY: help install all catalog fetch build translate docs notebooks notebook-templates lab snapshot decompress verify test lint reference lock clean

help:
	@echo "make install   create $(VENV) and install development and notebook dependencies"
	@echo "make all       catalog -> fetch -> build -> docs -> notebooks -> verify -> tests/lint -> snapshot"
	@echo "make catalog  save the three site language versions and build data/catalog"
	@echo "make fetch    download every source document to data/raw/files"
	@echo "make build    rebuild data/arm_customs_stats.duckdb from local raw data"
	@echo "make translate refresh translations in the built database without reparsing files"
	@echo "make docs     generate inventories and the data dictionary"
	@echo "make notebooks execute all three language notebooks and save outputs"
	@echo "make notebook-templates regenerate notebook templates from scripts/generate_notebooks.py"
	@echo "make lab      open JupyterLab with the repository documentation"
	@echo "make snapshot export all tables/views to Parquet and compress DuckDB with Zstandard"
	@echo "make decompress restore the working DuckDB from the compressed snapshot"
	@echo "make verify    run database and documentation quality gates"
	@echo "make test     run unit and built-database regression tests"
	@echo "make lint     run ruff"
	@echo "make reference update the HS reference from official EEC PDFs"
	@echo "make lock     regenerate requirements.lock (requires uv)"

install:
ifdef UV
	$(UV) venv --allow-existing $(VENV)
	$(UV) pip install --python $(VENV)/bin/python -r requirements.lock
	$(UV) pip install --python $(VENV)/bin/python --no-deps -e .
else
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -r requirements.lock
	$(VENV)/bin/python -m pip install --no-deps -e .
endif

all: catalog fetch build docs notebooks verify test lint snapshot

catalog:
	$(RUN) catalog

fetch:
	$(RUN) fetch

build:
	$(RUN) build

translate:
	$(RUN) translate

docs:
	$(RUN) docs

notebooks:
	$(PY) scripts/run_notebooks.py

notebook-templates:
	$(PY) scripts/generate_notebooks.py

lab:
	$(VENV)/bin/jupyter lab --config scripts/jupyter_lab_config.py docs

snapshot:
	$(RUN) snapshot

decompress:
	$(RUN) decompress

verify:
	$(RUN) verify

test:
	PYTHONPATH=src $(PY) -m pytest -q

lint:
	$(PY) -m ruff check src scripts tests

reference:
	PYTHONPATH=src $(PY) scripts/update_hs_reference.py

lock:
	uv pip compile pyproject.toml --extra dev --extra notebook --python-version 3.10 --generate-hashes --output-file requirements.lock

clean:
	rm -f data/arm_customs_stats.duckdb data/*.building.duckdb data/*.building.duckdb.wal
