# Testing and status rules

The repository separates **host-only development** from **physical-phone tests**.
No phone-side item is complete until its observation is recorded.

## Host-only checks

Run on Wimbledon without a phone:

```sh
make test
```

This runs:

- unit tests for the T8030 payload math and payload sizes
- unit tests for the launcher gate logic and state file
- unit tests for the read-only diagnostics and panel state (`tests/unit/test_diag.py`)
- a compile check for the PC trigger kernel module

CI also runs shellcheck, Python byte-compilation and the release package
checksum check. `make test` itself does not run those.

`make test` is allowed to pass without a phone. It does not prove pwned DFU,
touch, Wi-Fi, storage or desktop behavior.

In a VM without `/lib/modules/$(uname -r)/build`, use
`bash scripts/kernel-build-env.sh --build` (or `make module-check`). It
downloads the pinned Ubuntu 7.0.0-38 headers into `build/kernel-env/`, checks
SHA-256, builds with `W=1` and never loads the module. `pc-trigger/tests/test_t8030.c`
checks the payload sizes/hash math and that every exploit write fits its fixed
array (`se2020_slot`).

Simulated devices are not hardware results. `diag.self_test()` creates temporary
sysfs trees for: none, normal iOS, all four recovery PIDs, plain DFU, pwned DFU,
wrong CPID, wrong PWND tag, CPID only, other Apple, non-Apple skipped, DFU
preferred over iOS, multiple xHCI controllers, ASM1142 quirk and full serial/ECID
redaction.

## Read-only live checks on Wimbledon (no exploit, no writes)

```sh
python3 launcher/diag.py                 # full report: port, mode, controller, tools
python3 launcher/diag.py --device-only   # one line: mode and next step
python3 launcher/diag.py --json --redact # machine-readable, every USB serial removed
python3 launcher/diag.py --self-test     # 20 simulated USB/device scenarios, no hardware
python3 launcher/diag.py --build-check   # compile payload test + module, never load
python3 launcher/diag.py --watch --wait-dfu   # live mode change monitor
python3 launcher/diag.py --save-log      # redacted report under logs/
bash scripts/qualify-wimbledon.sh        # one-click read-only qualification + recovery report
bash scripts/qualify-host.sh             # backwards-compatible wrapper for the same utility
make qualify                             # same one-click utility
se2020-linux qualify                     # same utility from the launcher
se2020-linux options                     # OS ranking text
se2020-linux capabilities                # verified versus experimental split
make module-check                        # rootless isolated header setup + W=1 module compile
make test-payload                        # payload math, provenance sizes, buffer bounds
```

When `ideviceinfo` is installed and the phone is in normal iOS mode, `diag.py`
also prints `ProductType`, `ProductVersion`, `BuildVersion` and `HardwareModel`.
It never prints serial, UDID or ECID.

Modes from `diag.py`: `normal` (05ac:12a8), `recovery` (05ac:1281), `dfu`
(05ac:1227 without a valid PWND tag), `pwned_dfu` (05ac:1227 with `CPID:8030`
and `PWND:[usbliter8]`), `none`, `other_apple`. A pwned result counts as observed
only after `diag.py` or `lsusb -v -d 05ac:1227` shows both tags.

`python3 launcher/diag.py --watch --wait-dfu` exits 0 when the phone reaches
plain or pwned DFU. It prints a line for every mode change.

## Graphical panel and guide

```sh
se2020-linux panel    # unified local web page, read-only toward the phone
se2020-linux guide    # existing graphical DFU guide with countdown
```

The panel shows device information, host compatibility, DFU assistance, PC-only
exploit research and readiness, native Linux development, iOS downgrade and
jailbreak research, backup and recovery, hardware qualification, diagnostic logs
and project status. It has no destructive action.

## Physical-phone checks

### A graphical DFU guide

`scripts/guide-dfu.sh` opens a local web page with a manual Start button, a
10-second preparation countdown, spoken instructions, audible beeps, a large
countdown, a progress bar and a button diagram. The current action is green and
the next action is yellow. It watches USB in real time, advances from the
screen-black stage on a USB change (with a 10 s safety fallback), and stops when
`05ac:1227` is confirmed. It does not use `ideviceenterrecovery`, because iOS
26.5 refused it. It writes nothing to the phone. It does not run the exploit.

### B gated boot tests

1. `pwned-dfu` — the USB serial shows `CPID:8030 ... PWND:[usbliter8]`.
2. `ram-touch` — `/dev/input/event*` touches are observed.
3. `ram-wifi` — `wlan0` scans, associates and gets DHCP.
4. `ram-storage` — Orchard's NVMe read check completes.
5. `disk-desktop` — XFCE and Onboard run from a PC disk file.
6. `internal-install` — **destructive**; only after 1–5 pass.
7. `cold-boot` — repeat the PC trigger and boot the internal install.
8. `persistence` — a test file survives a reboot.
9. `suspend` — if this fails, use cold boot instead.
10. `charging` — report the actual D79 behavior.

The launcher writes results to `state/results.json`. `scripts/install-internal.sh`
refuses to run unless the pwned-DFU, RAM and disk-file gates have recorded
passes.

## Labels

Only use the words **completed development** for host-side code that has passed
its unit/compile checks. A phone-side hardware step is **PHONE TEST REQUIRED**
until its observation is recorded here. Never describe CI output as a hardware
test; GitHub's runner has no iPhone attached. Also used: `EXPERIMENTAL`,
`UNAVAILABLE`, `REQUIRES RP2350 HARDWARE`, `VERIFIED`.

## Recording a result

```sh
se2020-linux record pwned-dfu pass "CPID:8030 ... PWND:[usbliter8] on D79"
se2020-linux status
```

Store the device serial number and ECID privately; redact them from public logs.
