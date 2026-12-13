.DEFAULT_GOAL := help
PYTHON ?= python3
COMPOSE ?= docker compose
DEVTOOLS = $(PYTHON) scripts/botecopro.py
ANDROID_REPEAT ?= 1

.PHONY: help bootstrap check doctor status test lint build dev logs down tooling-test mobile-check android-doctor android-build android-smoke android-integration android-evidence evidence-audit report verify
help:
	@printf '%s\n' 'bootstrap  Checkout pinned component revisions' 'check      Validate template metadata and tests' 'doctor     Check initialized and pinned revisions' 'status     Show workspace status' 'test/lint/build  Run component targets' 'dev/logs/down    Manage optional Compose environment' 'tooling-test     Run mobile tooling unit tests' 'mobile-check/verify  Flutter validation' 'android-doctor/build/smoke/integration/evidence  Android test tooling' 'evidence-audit/report  Review local evidence'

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

# Android tooling is opt-in and uses the pinned app.
tooling-test:
	$(DEVTOOLS) tooling-test

mobile-check:
	$(DEVTOOLS) flutter-check
	$(DEVTOOLS) flutter-test

android-doctor android-build android-smoke evidence-audit report verify:
	$(DEVTOOLS) $@

android-integration:
	$(DEVTOOLS) android-integration --repeat $(ANDROID_REPEAT)

android-evidence:
	$(DEVTOOLS) android-evidence --evidence-source synthetic --repeat $(ANDROID_REPEAT)
