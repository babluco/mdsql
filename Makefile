.PHONY: install dev test build uninstall clean

EXTRAS ?=

install:
ifdef EXTRAS
	./install.sh --extras $(EXTRAS)
else
	./install.sh
endif

dev:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev]"

test:
	python3 -m pytest tests/ -v

build:
	python3 -m build

uninstall:
	./install.sh --uninstall

clean:
	rm -rf build/ dist/ *.egg-info .venv
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
