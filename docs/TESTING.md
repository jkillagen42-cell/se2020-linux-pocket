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
- a compile check for the PC trigger kernel module

CI also runs shellcheck, Python byte-compilation and the release package
checksum check. `make test` itself does not run those.

`make test` is allowed to pass without a phone. It does not prove pwned DFU,
touch, Wi-Fi, storage or desktop behavior.

## Physical-phone checks

Run with the iPhone attached to Wimbledon:

```sh
make phone-test
```

To enter DFU mode for gate 1 without relying on automatic Recovery Mode, run
`scripts/guide-dfu.sh`. It starts a graphical browser guide with a manual Start
button, a 10-second preparation countdown, spoken instructions, audible beeps,
a large countdown, a progress bar and a button diagram. The current action is
green and the next action is yellow. It watches USB in real time, advances from
the screen-black stage on a USB change (with a 10 s safety fallback), and stops
when `05ac:1227` is confirmed. It does not use `ideviceenterrecovery`, because
iOS 26.5 refused it. It writes nothing to the phone.

This runs the interactive gates in order:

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
test; GitHub's runner has no iPhone attached.

## Recording a result

```sh
se2020-linux record pwned-dfu pass "CPID:8030 ... PWND:[usbliter8] on D79"
se2020-linux status
```

Store the device serial number and ECID privately; redact them from public logs.
