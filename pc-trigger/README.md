# PC-only xHCI trigger

This directory contains the development implementation for the first physical
phone gate: getting an iPhone SE 2020 (D79, A13/T8030) into pwned DFU without an
RP2350 board.

## What is implemented

- `xhci_short.c`: a Linux kernel module that finds a PCI xHCI controller,
  temporarily takes it over, resets a USB2 port, addresses the device and can
  submit Setup Stage TRBs with a short transfer length.
- `t8030_exploit.c`: a port of the public `usbliter8` T8030 setup sequence to
  the transport operations supplied by `xhci_short.c`.
- `t8030_payloads.h`: the T8030 shellcode and request handler bootstrap data
  used by the sequence.

## Test it without erasing anything

The phone must be in **DFU mode** and attached by USB to Wimbledon. Build and
load the module:

```sh
make -C pc-trigger
sudo insmod pc-trigger/se2020_xhci.ko port=0 timeout_ms=15000 mode=0
cat /sys/module/se2020_xhci/parameters/result
sudo rmmod se2020_xhci
```

`port=0` scans a connected xHCI port. A numbered port can be given if several
ports are connected. The module temporarily unbinds `xhci_hcd` and rebinds it
on exit; it never writes to flash.

- `mode=0`: raw short Setup Stage TRBs, matching the Pico's PIO sequence.
- `mode=1`: the same sequence with a status-stage TRB after each short setup.
- `mode=2`: diagnostic only: address the device and report the selected port
  and speed; send no short setup.

Result values are `1` (pwned), `2` (already pwned), `0` (not pwned) and negative
errors. The pwned verification in this first build is based on the controller's
completion; the launcher also checks `lsusb`/`orchard devices` after rebinding.

This is **experimental**. An xHCI host controller generates USB tokens itself;
unlike the RP2350 PIO implementation it cannot freely send every raw token that
the `usbliter8` research uses. In this build the T8030 `reset_dma_buf` raw OUT
step is left as a no-op; the short Setup Stage path and all other T8030 setup
bursts are present. The first phone test must show whether a short Setup Stage
TRB with a 4-byte transfer length is emitted and accepted. Do not erase iOS
until the pwned-DFU gate is observed and recorded.
