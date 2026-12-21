SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

.PHONY: test test-python test-module phone-test package clean install-launcher host-setup qualify

test: test-python test-module

test-python:
	python3 -m unittest discover -s tests/unit -v

test-module:
	$(MAKE) -C pc-trigger test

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
	bash scripts/qualify-host.sh
