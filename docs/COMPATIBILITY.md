# Host and device compatibility

Checked on 2026-12-21. This file separates what the code reads from sysfs from
what is proven on hardware.

## iPhone USB modes

| Mode | USB ID | How it is detected | What the project does with it |
| --- | --- | --- | --- |
| Normal iOS | `05ac:12a8` | sysfs `idVendor`/`idProduct` | Show device info; backup; DFU guide |
| Recovery Mode | `05ac:1281` (also `1280`, `1282`, `1283`) | sysfs IDs | DFU guide moves to DFU without a restore |
| DFU, not pwned | `05ac:1227`, serial has no `PWND:[usbliter8]` | sysfs ID and serial | Show DFU; the experimental trigger may be attempted only with approval |
| Pwned DFU | `05ac:1227`, serial has `CPID:8030` and `PWND:[usbliter8]` | sysfs `serial` (fallback: `lsusb -v`) | Gate `pwned-dfu` may be recorded; RAM test is next |
| Other Apple | any other `05ac:*` | sysfs IDs | Shown as `other_apple`; no action |

Detect it with:

```sh
python3 launcher/diag.py --device-only
python3 launcher/diag.py --watch --wait-dfu
```

`launcher/diag.py` only reads sysfs. It never sends USB control requests.

## Wimblton host expectations

| Item | Expected | Notes |
| --- | --- | --- |
| OS | Zorin OS 18.2 (Ubuntu 24.04 base) | `host/setup-wimbledon.sh` checks this |
| Kernel | 7.0 series | Kernel headers must match `uname -r` to build the module |
| CPU / RAM | Ryzen 7 2700 / 16 GB | Not a hard requirement |
| GPU | RTX 2070 | Not used; phone desktop is CPU-rendered |
| USB controller | xHCI, Apple DFU device on controller `0000:03:00.0` | Recorded on 2026-12-19: ASM1142 (`1b21:1242`) |

## The ASM1142 controller (`1b21:1242`)

- It is an xHCI host controller driven by the Linux `xhci-pci` driver on kernels 2.6.31 through the 7.x series.
- The kernel applies `XHCI_NO_64BIT_SUPPORT` for this controller because it misreports 64-bit DMA. The trigger module sets a 64-bit DMA mask first and falls back to 32-bit if that fails, and it writes 64-bit xHCI registers high-dword first. This path has **not** been run on the physical controller by this project.
- It is a host-only controller. It cannot act as a USB device. The `usbliter8` bug needs malformed, out-of-spec USB packets; whether an xHCI Setup Stage TRB with a 4-byte length can produce them is **unverified**.
- The trigger unbinds `xhci_hcd` from this controller while it runs. Any keyboard, mouse, disk or other device on that controller disconnects briefly. If the module or driver fails to rebind, `modprobe xhci_pci` or a reboot is needed.

See `docs/PC_ONLY_FEASIBILITY.md` for the full feasibility analysis.

## Build compatibility

- `make -C pc-trigger` needs `/lib/modules/$(uname -r)/build`.
- `bash scripts/kernel-build-env.sh --build` (or `make module-check`) builds in
  an isolated rootless environment: it uses the installed headers on Wimblton,
  or downloads the pinned Ubuntu `7.0.0-38-generic` header packages from
  `deps.lock`, verifies SHA-256 and extracts them under `build/kernel-env/`.
  No apt or sudo is needed.
- `make -C pc-trigger test-payload` builds and runs the payload math/provenance/
  bounds test without kernel headers.
- `python3 launcher/diag.py --build-check` runs both checks (it uses isolated
  headers under `build/kernel-env/` when native headers are absent) and reports
  whether `se2020_xhci` is loaded. It never loads the module.
- `make -C pc-trigger test` compiles the module against native headers and then
  runs the payload test. It does not load the module.

## Environment used for the 2026-12-21 cloud session

Ubuntu 24.04.5, kernel `7.0.0-38-generic`, vendor `Cloud Hypervisor`, no
`/sys/bus/usb`, no `/dev/bus/usb`, no `lsusb`, no `lspci`, no `ideviceinfo`, no
`orchard`, no `sudo`. Kernel headers were obtained rootless from the Ubuntu
archive and verified; the module compiled with `W=1` and 0 warnings. Live phone
diagnostics were not run. Simulated-device self-tests, unit tests, the panel in
headless browser at 1024 px and 390 px and the qualification report were run.
The one-click report and module compile must still be confirmed on Wimblton; see
`docs/OUTSTANDING.md`.

## Limits

- A passing unit test is not a hardware test.
- CI has no iPhone attached.
- No phone gate is recorded as passed.
