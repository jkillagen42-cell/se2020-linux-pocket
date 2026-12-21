SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

.PHONY: test test-python test-module test-payload module-check phone-test package clean install-launcher host-setup qualify capabilities

test: test-python test-module

test-python:
	python3 -m unittest discover -s tests/unit -v

test-module:
	$(MAKE) -C pc-trigger test

test-payload:
	$(MAKE) -C pc-trigger test-payload

# Rootless isolated kernel build with pinned Ubuntu headers; never loads the module.
module-check:
	bash scripts/kernel-build-env.sh --build

phone-test:
	python3 launcher/se2020.py menu

package:
	bash scripts/package-release.sh

clean:
	rm -rf build dist state/ipsw logs
	$(MAKE) -C pc-trigger clean

install-launcher:
	bash host/install-launcher.sh

host-setup:
	bash host/setup-wimbledon.sh

qualify:
	bash scripts/qualify-wimbledon.sh

capabilities:
	python3 launcher/se2020.py capabilities
