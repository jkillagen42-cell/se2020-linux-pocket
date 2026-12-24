# PC-only xHCI module compile and audit

Date: 2026-12-21. Scope: `pc-trigger/` only. No module was loaded, no USB
controller was reset and no phone storage was written.

## Isolated compile environment

`scripts/kernel-build-env.sh` (rootless) downloads the pinned Ubuntu
`7.0.0-38-generic` headers packages from `deps.lock`, verifies both SHA-256
digests and extracts them with `dpkg-deb` under `build/kernel-env/`. It never
uses `apt`, `sudo` or `/lib/modules`. On Wimblton it uses
`/lib/modules/$(uname -r)/build` when present.

Pinned inputs:

| Package | SHA-256 |
| --- | --- |
| `linux-hwe-7.0-headers-7.0.0-38_7.0.0-38.38~24.04.4_all.deb` | `8806dc00159307a485e7608ed52cc2482b0cdb6211550f55354586afef5e7e5e` |
| `linux-headers-7.0.0-38-generic_7.0.0-38.38~24.04.4_amd64.deb` | `44e6fa84a94dc7f8efbb85d48822a0030bd1e0e20f3696924f4d86834239931f` |

## Compile evidence

Command: `bash scripts/kernel-build-env.sh --build`

| Check | Result |
| --- | --- |
| Host | Ubuntu 24.04.5, kernel `7.0.0-38-generic`, x86_64, Cloud Hypervisor VM (no USB bus) |
| Compiler | `cc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0` |
| Headers | Isolated `7.0.0-38-generic` headers (`include/generated/utsrelease.h` checked) |
| Module | `pc-trigger/se2020_xhci.ko` built, 539,264 bytes |
| Vermagic | `7.0.0-38-generic SMP preempt mod_unload modversions` |
| `W=1` compiler warnings | 0 after the fixes below (the only notes are the Ubuntu header package's compiler/pahole version notes) |
| BTF | Skipped by the headers build because `vmlinux` is not shipped; expected |
| Module loaded | No |

Payload test (`make -C pc-trigger test-payload`): `test_t8030: ok`.

## Payload provenance and buffer bounds

- `third_party/handler_t8030.h` and `third_party/shellcode_t8030.h` match the
  pinned public usbliter8 commit `479dbbf4ad80e4a454e0779d1b4d1ec5eb0d7bd5`
  byte for byte (SHA-256 `c11ebfe5…` and `3a41cfac…`).
- Payload sizes: shellcode 1136 bytes, handler 148 bytes.
- New `se2020_slot()` exposes the exploit's DMA-underflow slot formula. The new
  bounds test in `tests/test_t8030.c` checks every write in
  `t8030_exploit_run()` against its fixed array:
  - `shc[0x204]`: highest slot 514 < 516.
  - `panicdepth_ow_buffer[0x33]`: highest slot 49 < 51.
  - `bss_my_beloved[0x1800]`: highest address slot 4972 < 6144; the
    `crazy_transfer(..., 0x140c)` range ends at 5131 < 6144.
  - `lockref_smash_buffer[0x82]`: `buf + 1` with 0x81 words ends at 129 < 130.

## Code findings and fixes

1. **`W=1` format warning fixed.** `host_set_detail()` now has
   `__printf(1, 2)`. It was the only compiler warning in the module.
2. **Partial transfer on ring exhaustion fixed.** `host_setup_short_impl()` and
   `host_control()` now reserve all TRBs they need before writing; before, a
   two-TRB setup/status pair could leave one un-rung TRB at the ring limit.
   `test_t8030` and the module compile confirm the fix.
3. **Result parameter documentation corrected.** The code sets `1` when the
   sequence was sent, `3` for address-only mode and a negative errno on error.
   It never sets `2` (the old README and `pwn.sh` case called it "already
   pwned"). `MODULE_PARM_DESC` and `pc-trigger/README.md` now match the code;
   `pwn.sh` still accepts `2` as a reserved value.
4. **pwned-DFU verification is external.** The module reports only controller
   completion. `scripts/pwn.sh` verifies `CPID:8030` + `PWND:[usbliter8]` with
   `lsusb` before it records the gate.

## Remaining audit notes (unchanged behaviour, hardware questions)

- Command and transfer rings have no Link TRB or cycle toggle. `host_xfer_add()`
  refuses to exceed 65,536 TRBs instead of wrapping; the T8030 sequence uses
  about 25,000 TRBs, so it fits. Command ring use is minimal (under 256).
- `host_setup_short_impl()` in mode 1 queues setup + status and waits for one
  transfer event. A second completion event can remain for the next wait.
- `host_out_data1()` sends a lone Data Stage TRB with Immediate Data. xHCI may
  reject a data stage with no Setup Stage. This is an approximation of
  usbliter8's raw OUT/DATA1 step, not an equivalent.
- `host_match_dfu()` walks up to the first PCI ancestor and compares it with
  the controller, so the controller is chosen from the attached `05ac:1227`
  device. `host_find_port()` picks the first connected port on that controller;
  if another device shares that controller, `port=N` can select the right port.
- `host_choose_controller()` trusts an explicit `bdf` without checking that a
  DFU device is attached; `scripts/pwn.sh` checks `lsusb` before loading.
- `host_take()` detaches `xhci_hcd` and requests BAR0. If BAR0 was already
  requested it warns and maps anyway, as an emergency path.
- **Unproven on hardware:** whether ASM1142 (or any xHCI controller) emits a
  4-byte Setup transaction instead of rejecting the TRB, whether the lone Data
  Stage TRB is accepted, and whether xHCI completion timing matches the RP2350
  PIO sequence. No public PC-only A13 `usbliter8` success exists.

## What must happen on Wimblton

1. `bash scripts/kernel-build-env.sh` then `--build` (or `make module-check`)
   against the installed 7.0-series headers.
2. `python3 launcher/diag.py --build-check` — expects payload test ok, module
   built, module not loaded.
3. Only with explicit approval: read `docs/PC_ONLY_FEASIBILITY.md`, then run
   `SE2020_XHCI_MODE=2 scripts/pwn.sh` (address only) before any mode 0 run.
   Never erase iOS to test the trigger.
