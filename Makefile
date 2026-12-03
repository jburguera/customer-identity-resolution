.PHONY: setup clean data test-gen build

PYTHON := .venv/bin/python
SEED := 20261202
DBT := .venv/bin/dbt
DBT_ARGS := --profiles-dir . --project-dir .
# Snapshot to build: the latest folder in data/raw unless given (make build SNAPSHOT=2026-05-31)
SNAPSHOT ?= $(lastword $(sort $(notdir $(wildcard data/raw/*))))

# Create a local virtualenv and install pinned dependencies
setup:
	mkdir -p build
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

# Generate both snapshots, the ground truth and data/MANIFEST.sha256
data:
	$(PYTHON) -m generator --out data --seed $(SEED)

# Test the generator output (run `make data` first)
test-gen:
	$(PYTHON) -m pytest tests_py -q

# Build and test every dbt model for one snapshot
build:
	mkdir -p build
	$(DBT) build $(DBT_ARGS) --vars '{snapshot_date: "$(SNAPSHOT)"}'

# Remove the virtualenv and every generated build artifact
clean:
	rm -rf .venv build target logs dbt_packages
