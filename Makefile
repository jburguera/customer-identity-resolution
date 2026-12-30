.PHONY: setup clean data test-gen build stability results all

PYTHON := .venv/bin/python
SEED := 20261202
DBT := .venv/bin/dbt
DBT_ARGS := --profiles-dir . --project-dir .
# Snapshot to build: the latest folder in data/raw unless given (make build SNAPSHOT=2026-05-31)
SNAPSHOTS = $(sort $(notdir $(wildcard data/raw/*)))
SNAPSHOT ?= $(lastword $(SNAPSHOTS))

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

# Build the first and the last snapshot and check that person ids stay stable between them
stability: $(DBT)
	$(MAKE) build SNAPSHOT=$(firstword $(SNAPSHOTS))
	$(PYTHON) scripts/keep_snapshot.py $(firstword $(SNAPSHOTS))
	$(MAKE) build SNAPSHOT=$(lastword $(SNAPSHOTS))
	$(PYTHON) scripts/keep_snapshot.py $(lastword $(SNAPSHOTS))
	$(PYTHON) scripts/stability.py

# Write docs/results.md (and the results block of both READMEs) from build/results.duckdb
results:
	$(PYTHON) scripts/write_results.py

# Everything from scratch: data and its tests, both snapshots, stability and the results page
all: $(DBT)
	$(MAKE) data
	$(MAKE) test-gen
	$(MAKE) stability
	$(MAKE) results

# Set up the virtualenv only when it is missing (for example after make clean)
$(DBT):
	$(MAKE) setup

# Remove the virtualenv and every generated build artifact
clean:
	rm -rf .venv build target logs dbt_packages
