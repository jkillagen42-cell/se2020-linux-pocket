KERNELRELEASE ?= $(shell uname -r)
KDIR ?= /lib/modules/$(KERNELRELEASE)/build
PWD := $(shell pwd)

obj-m += se2020_xhci.o
se2020_xhci-y := xhci_short.o t8030_exploit.o

CFLAGS_t8030_exploit.o += -std=gnu11 -Wall -Wextra

.PHONY: all module clean test test-payload module-check audit-build

all: module

module:
	$(MAKE) -C $(KDIR) M=$(PWD) modules

clean:
	$(MAKE) -C $(KDIR) M=$(PWD) clean

# This is a host-only unit test of the transport payload builder and buffer
# bounds. It does not require kernel headers, a phone or a loaded module.
test-payload:
	$(CC) -std=gnu11 -Wall -Wextra -I. -o test_payloads tests/test_t8030.c
	./test_payloads
	rm -f test_payloads

test: module test-payload

# Rootless isolated build with pinned Ubuntu headers (see scripts/kernel-build-env.sh).
module-check:
	bash $(PWD)/../scripts/kernel-build-env.sh --build

audit-build: module-check
