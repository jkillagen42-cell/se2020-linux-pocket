# PC-only xHCI trigger

This directory contains the development implementation for the first physical
phone gate: getting an iPhone SE 2020 (D79, A13/T8030) into pwned DFU without an
RP2350 board.

## What is implemented

- `xhci_short.c`: a Linux kernel module that finds the PCI xHCI controller
  that owns the Apple DFU device (`05ac:1227`), temporarily takes it over,
  resets a USB2 port, addresses the device and can submit Setup Stage TRBs
  with a short transfer length. It does not take over any other xHCI
  controller on a multi-controller PC. 32-byte and 64-byte device contexts
  are supported.
- `t8030_exploit.c`: a port of the public `usbliter8` T8030 setup sequence to
  the transport operations supplied by `xhci_short.c`.
- `t8030_payloads.h`: the T8030 shellcode and request handler bootstrap data
  used by the sequence.

## Build it without loading

Isolated rootless build with pinned Ubuntu 7.0.0-38 headers (never loads):

```sh
bash scripts/kernel-build-env.sh --build     # or: make module-check
make -C pc-trigger test-payload              # payload math and buffer bounds
```

See `docs/MODULE_AUDIT.md` for the 2026-12-21 compile evidence and audit findings.

## Test it without erasing anything

The phone must be in **DFU mode** and attached by USB to Wimbledon. Do not load
the module without explicit approval. Build and load:

```sh
make -C pc-trigger
sudo insmod pc-trigger/se2020_xhci.ko port=0 timeout_ms=15000 mode=0
cat /sys/module/se2020_xhci/parameters/result
cat /sys/module/se2020_xhci/parameters/detail
sudo rmmod se2020_xhci
```

By default (`bdf=""`) the module picks the xHCI controller that owns the
connected Apple DFU device. Set `bdf=0000:03:00.0` (or
`SE2020_XHCI_BDF=0000:03:00.0` for `scripts/pwn.sh`) to select a controller
explicitly. If no Apple DFU device is found, the module refuses to touch any
controller and records that in `detail`. `port=0` scans a connected port on
the selected controller. The module temporarily unbinds `xhci_hcd` and rebinds
it on exit; it never writes to flash.

- `mode=0`: raw short Setup Stage TRBs, matching the Pico's PIO sequence.
- `mode=1`: the same sequence with a status-stage TRB after each short setup.
- `mode=2`: diagnostic only: address the device and report the selected port
  and speed; send no short setup.

Result values are `1` (sequence sent — verify `PWND:[usbliter8]` separately with
`lsusb`), `3` (address-only diagnostic), `0` (not run) and negative errors.
`2` is reserved; the module does not set it today. The pwned-DFU verification is
external: `scripts/pwn.sh` checks `lsusb -v -d 05ac:1227` for `CPID:8030` and
`PWND:[usbliter8]` after rebinding before it records the gate.

This is **experimental**. An xHCI host controller generates USB tokens itself;
unlike the RP2350 PIO implementation it cannot freely send every raw token that
the `usbliter8` research uses. In this build the T8030 `reset_dma_buf` raw
OUT/DATA1 step is approximated by a lone Data Stage TRB with immediate data and
no Setup Stage before it. The short Setup Stage path and all other T8030 setup
bursts are present. The first phone test must show whether a short Setup Stage
TRB with a 4-byte transfer length is emitted and accepted, and whether the lone
Data Stage TRB is accepted. Do not erase iOS until the pwned-DFU gate is
observed and recorded.
