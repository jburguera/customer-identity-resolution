.PHONY: setup clean

# Create a local virtualenv and install pinned dependencies
setup:
	mkdir -p build
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

# Remove the virtualenv and every generated build artifact
clean:
	rm -rf .venv build target logs dbt_packages
