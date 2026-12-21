# Physical iPhone SE 2020 tests

These tests require the physical `iPhone12,8` (D79, A13/T8030) plus Wimbledon and
a USB cable. They are not CI tests. Record only what you actually observe.

## Before Gate 1 — read-only qualification on Wimblton

Run `bash scripts/qualify-wimbledon.sh` (or `se2020-linux qualify`) with the
phone attached in normal iOS mode. It is read-only, never loads a module and
never resets USB. Check the saved redacted report under `logs/qualify-*.txt` and
follow its recovery instructions if anything fails.

## Gate 1 — pwned DFU

1. Put the iPhone in DFU mode. `scripts/guide-dfu.sh` starts a graphical
   browser guide with a manual Start button, a 10-second preparation countdown,
   spoken instructions, beeps, a progress bar, a button diagram and live USB
   detection. The current action is green and the next action is yellow. It
   advances from the screen-black stage when USB changes (10 s safety fallback)
   and stops when DFU is confirmed. It does not use `ideviceenterrecovery`,
   because iOS 26.5 refused that request. From iOS it guides the direct
   iOS-to-DFU button steps. It also handles a phone already in Recovery Mode.
2. Run `scripts/pwn.sh`.
3. Confirm `lsusb -v -d 05ac:1227` shows `CPID:8030` and
   `PWND:[usbliter8]`.
4. Record:

```sh
se2020-linux record pwned-dfu pass "CPID:8030 PWND:[usbliter8]"
```

If the module sends the sequence but the serial does not show `PWND`, record `fail`
and stop. The module does not write storage.

## Gate 2 — RAM hardware-check

With the phone still pwned, run:

```sh
scripts/ram-test.sh
```

Observe the `hardware-check` report. Record each actual result separately:

```sh
se2020-linux record ram-touch pass|fail "what you saw"
se2020-linux record ram-wifi pass|fail "what you saw"
se2020-linux record ram-storage pass|fail "what you saw"
```

Do not record a pass for a check the report skipped or that you did not observe.

## Gate 3 — disk-file XFCE desktop

Run:

```sh
scripts/disk-test.sh
scripts/provision-desktop.sh
```

The second and third commands require the disk-file Linux to be running and on
Wi-Fi. In a console on the phone sign in as `tablet` and run:

```sh
se2020-desktop-start
```

Test touch, the Onboard keyboard, the file manager, Wi-Fi and the terminal. If they
work, record `disk-desktop`; otherwise record `fail` and fix the D79 driver before
erasing iOS.

## Gate 4 — internal install (destructive)

Only after gates 1–3 are recorded as passed:

```sh
scripts/install-internal.sh
```

This erases iOS 26.5. After the internal Linux boots, provision XFCE/Onboard with
`scripts/provision-desktop.sh` and test it again. Record `internal-install` only
after the internal boot and desktop actually work.

## Post-install

Test and record `cold-boot`, `persistence`, `suspend`, `charging` and
`recovery-ios`. Known D79 gaps from Orchard: GPU desktop, native display,
audio, camera, backlight and charging. If suspend fails, use cold boot; if
charging fails, report it instead of claiming a pocket-ready device.
