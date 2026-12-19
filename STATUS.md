# Status

**No physical-phone result is recorded yet.** Do not mark a phone-side item complete until the result is entered here with the date and the `STATUS.md` note from the launcher.

Legend:

- **HOST DEV COMPLETE** — implemented and checked on Wimbledon/Zorin only, with no phone involved.
- **PHONE TEST REQUIRED** — cannot be completed without the physical iPhone SE 2020.
- **DESTRUCTIVE — PHONE TEST REQUIRED** — erases iOS or storage and must not run until the preceding gates pass.

## Host development on Wimbledon

| Area | State | Notes |
| --- | --- | --- |
| Repository scaffold, docs and packaging | HOST DEV COMPLETE | Source archive and checksums are produced on the host. |
| Zorin 18.2 dependency setup | HOST DEV COMPLETE | `host/setup-wimbledon.sh`; no phone writes. |
| PC-only xHCI trigger source and unit tests | HOST DEV COMPLETE | Compile/unit tests only; the T8030 `reset_dma_buf` raw OUT step is currently a no-op over xHCI, and the hardware trigger remains a phone test. |
| Launcher menu and gating logic | HOST DEV COMPLETE | The install action refuses to run without recorded gate results. |
| XFCE + Onboard rootfs configuration | HOST DEV COMPLETE | Files are staged for installation; not yet tested on the phone. |
| Recovery scripts and instructions | HOST DEV COMPLETE | Instructions only; restore/recovery is a phone test. |

## Physical iPhone SE 2020 tests

| Gate | State | What must be observed |
| --- | --- | --- |
| PC-only pwn trigger | PHONE TEST REQUIRED | `lsusb` or DFU serial shows `CPID:8030 ... PWND:[usbliter8]`. |
| Orchard RAM boot | PHONE TEST REQUIRED | `orchard run hardware-check` completes from pwned DFU. |
| Touch | PHONE TEST REQUIRED | `/dev/input/event*` reports the panel and touch clicks land correctly. |
| Wi-Fi | PHONE TEST REQUIRED | `wlan0` scans, associates and gets DHCP. |
| Storage read | PHONE TEST REQUIRED | `hardware-check storage` completes its NVMe read. |
| Disk-file desktop | PHONE TEST REQUIRED | XFCE and Onboard work from a PC disk file; internal storage stays untouched. |
| Internal install | DESTRUCTIVE — PHONE TEST REQUIRED | iOS is removed; Minimal Alpine boots from the internal NVMe. |
| Persistence | PHONE TEST REQUIRED | A test file survives a reboot into Linux. |
| Suspend/resume | PHONE TEST REQUIRED | If this fails, use cold boot or keep the device awake. |
| Charging/battery | PHONE TEST REQUIRED | Orchard lists charging as missing for D79; report the observed behavior. |
| Recovery to iOS | PHONE TEST REQUIRED | Latest signed IPSW restores through the documented recovery path. |

## Current verdict

**Not yet a proven working conversion.** The host-side development is in place; the physical-phone column is the gate. The erase step must stay blocked until the pwned-DFU, RAM and disk-file desktop gates are recorded as passed.

Record results with:

```sh
se2020-linux record <gate> pass|fail "what was observed"
```

The launcher stores them in `state/results.json`; only that file can unlock the destructive install.
