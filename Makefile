.PHONY: setup clean data test-gen

PYTHON := .venv/bin/python
SEED := 20261202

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

# Remove the virtualenv and every generated build artifact
clean:
	rm -rf .venv build target logs dbt_packages
