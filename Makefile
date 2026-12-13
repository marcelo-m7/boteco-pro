.DEFAULT_GOAL := help
PYTHON ?= python3
COMPOSE ?= docker compose

.PHONY: help bootstrap check doctor status test lint build dev logs down
help:
	@printf '%s\n' 'bootstrap  Checkout pinned component revisions' 'check      Validate template metadata and tests' 'doctor     Check initialized and pinned revisions' 'status     Show workspace status' 'test/lint/build  Run component targets' 'dev/logs/down    Manage optional Compose environment'

bootstrap:
	git submodule sync --recursive
	git submodule update --init --recursive --checkout

check:
	$(PYTHON) scripts/ecosystem.py check
	$(PYTHON) -m unittest discover -s tests -v

doctor:
	$(PYTHON) scripts/ecosystem.py doctor

status:
	git status --short
	git submodule status --recursive

test: check
	$(PYTHON) scripts/ecosystem.py run test

lint build:
	$(PYTHON) scripts/ecosystem.py run $@

dev:
	$(COMPOSE) up -d --build

logs:
	$(COMPOSE) logs --follow

down:
	$(COMPOSE) down
