# iPhone SE 2020 Linux Pocket Computer

Find and test the most reliable, functional and independently usable operating system for an iPhone SE 2020 (`iPhone12,8`, D79, Apple A13/T8030). The objective is operating-system independent: no OS, desktop or App Store is required. Two research paths are kept separate: native Linux and retaining iOS. See [`docs/OS_OPTIONS.md`](docs/OS_OPTIONS.md) for the evidence ranking.

This repository is for **Wimbledon**, a Zorin OS 18.2 host (Ubuntu 24.04 base, Linux 7.0) with an AMD Ryzen 7 2700, 16 GB RAM and an NVIDIA RTX 2070. The RTX is not required by this board; the Linux desktop is CPU-rendered.

## Target

- **Phone:** iPhone SE (2020), `iPhone12,8`, board D79, A13/T8030, iOS 26.5.
- **Path A — Native Linux:** Orchard + Minimal Alpine + XFCE + Onboard; iOS is erased only after the gates pass.
- **Path B — Retain iOS:** downgrade and jailbreak research that keeps iOS, App Store and hardware features where possible.
- **PC-only first:** both paths prefer the Linux PC without extra purchased hardware.
- **Boot:** tethered on every cold boot to Wimbledon + USB. There is no untethered A13 boot here.
- **Hardware:** Linux PC + USB cable only. No RP2350, no Pico, no paid software.

## What is proven — and what is not

Nothing in this repository has been tested on a physical iPhone yet. Read [`STATUS.md`](STATUS.md) before using anything destructive.

**Evidence-based answer today (2026-12-21 live re-check):** no alternative OS has a verified Linux/Android boot on this board. The only reliable configuration is the installed stock iOS (keep 26.5, or update to the signed iOS 27.3.1 or 27.3). Orchard lists D79 as installable but untested ("Tested by: Nobody yet"), needs an RP2350 board for pwned DFU, and its access routes do not cover iOS 26.5. If a minimal Linux is wanted later, Orchard Minimal Alpine is the best candidate to test — not a full desktop. Upstream Liter8 merged an experimental tethered custom iOS 27.2.1 port for D79 on 2026-12-21, but it needs an RP2350 board, loses SEP/passcode/Touch ID/Home Button, and its target build is now unsigned; this project does not produce or test it. Rank all options with `se2020-linux options`, and see `docs/CAPABILITIES.md` for the verified/experimental split.

The important open item is the boot entry. Orchard lists D79 as installable, but Orchard's A13 boot route uses `usbliter8`, which uses an RP2350 board. This repository builds a PC-only `usbliter8`-style trigger for the Linux PC. **No public, verified PC-only A13 trigger exists**; the xHCI transport in `pc-trigger/` is unverified.

The PC-only trigger is the first physical-phone gate:

1. It must leave the phone in **pwned DFU**: `PWND:[usbliter8]`.
2. A RAM boot must prove **touch**, **Wi-Fi** and **NVMe read**.
3. A disk-file desktop boot must prove **XFCE**, **Onboard**, touch and Wi-Fi without erasing iOS.
4. Only then does `scripts/install-internal.sh` erase iOS and install Linux to internal storage.

If the PC-only trigger does not pwn the phone, stop. Do not erase anything.

Path B result on 2026-12-21: iOS 26.5 is unsigned and no jailbreak covers it. The only downgrade route (Legacy-iOS-Kit, iOS 13.4–16.6.1) is tethered, needs an RP2350 board, and loses activation (iOS 14–15), Touch ID/passcode and the Home Button on D79. Liter8's experimental tethered custom iOS 27.2.1 port for D79 has the same RP2350 requirement and SEP limits. See [`docs/IOS_JAILBREAK.md`](docs/IOS_JAILBREAK.md) and [`docs/RESEARCH.md`](docs/RESEARCH.md).

**Software-only conclusion:** no PC + USB-cable-only installation or boot method exists for D79 as of 2026-12-21. `usbliter8` needs sub-8-byte USB Setup packets that standard PC host controllers cannot emit; the verified paths use an RP2350 board. The xHCI trigger in `pc-trigger/` is an unverified experiment. See [`docs/PC_ONLY_FEASIBILITY.md`](docs/PC_ONLY_FEASIBILITY.md).

## Quick start on Wimbledon

```sh
git clone https://github.com/jkillagen42-cell/se2020-linux-pocket.git
cd se2020-linux-pocket
bash host/setup-wimbledon.sh
~/.local/bin/se2020-linux
```

The terminal launcher opens an action menu. The desktop entry opens the unified graphical panel. For a one-click, read-only qualification report with recovery instructions, run:

```sh
bash scripts/qualify-wimbledon.sh     # or: se2020-linux qualify, or the Qualification desktop entry
```

## Tools

```sh
# Read-only device and host diagnostics (safe with the phone connected)
python3 launcher/diag.py
python3 launcher/diag.py --json --redact
python3 launcher/diag.py --watch --wait-dfu      # live USB mode monitor, exits on DFU
python3 launcher/diag.py --self-test             # 20 simulated USB/device scenarios, no hardware
python3 launcher/diag.py --build-check           # compile payload test + module, no load
python3 launcher/diag.py --save-log              # redacted report under logs/

# Isolated rootless kernel build (pinned Ubuntu headers under build/kernel-env/)
make module-check           # or: bash scripts/kernel-build-env.sh --build; never loads
make test-payload           # payload math, provenance sizes and buffer bounds

# Unified graphical panel (local web page, read-only toward the phone)
se2020-linux panel          # or: python3 launcher/panel.py

# Graphical DFU guide (local web page with countdown and live USB detection)
se2020-linux guide          # or: bash scripts/guide-dfu.sh

# Existing action menu and gates
se2020-linux menu
se2020-linux status
se2020-linux options        # OS options ranked by evidence, with blockers
se2020-linux capabilities   # physically verified versus experimental
se2020-linux qualify        # one-click read-only qualification + recovery report
make qualify                # same, via scripts/qualify-wimbledon.sh
```

The panel has sections for device information, host compatibility, DFU
assistance, PC-only exploit research and readiness, native Linux development,
iOS downgrade and jailbreak research, backup and recovery, hardware
qualification, diagnostic logs and project status. Labels say `VERIFIED`,
`HOST DEV COMPLETE`, `EXPERIMENTAL`, `AWAITING PHYSICAL TEST`, `UNAVAILABLE` or
`REQUIRES RP2350 HARDWARE`.

## Repository layout

```text
host/       Wimbledon/Zorin setup, dependency pins and host doctor
pc-trigger/ PC-only xHCI + usbliter8 T8030 source, payloads and tests
launcher/   terminal launcher, gate logic, diagnostics, web panel, research data
rootfs/     XFCE + Onboard configuration for the pocket desktop
scripts/    pwn, RAM, disk-file, install, launch, recovery, DFU guide and packaging
tests/      host-only unit tests and physical-phone test records
docs/       host, boot-chain, compatibility, feasibility, jailbreak, testing, recovery, risks, research
```

## Documentation

- [`STATUS.md`](STATUS.md) — host and phone state, phase status.
- [`AGENTS.md`](AGENTS.md) — rules for automated agents working in this repository.
- [`HANDOVER.md`](HANDOVER.md) — current handover and exact physical test steps.
- [`docs/OS_OPTIONS.md`](docs/OS_OPTIONS.md) — OS-independent ranking, evidence, lightweight versus desktop analysis, blockers.
- [`docs/CAPABILITIES.md`](docs/CAPABILITIES.md) — physically verified versus experimental split.
- [`docs/MODULE_AUDIT.md`](docs/MODULE_AUDIT.md) — isolated module compile evidence and code audit.
- [`docs/OUTSTANDING.md`](docs/OUTSTANDING.md) — tasks that genuinely need physical hardware.
- [`docs/RESEARCH.md`](docs/RESEARCH.md) — external research, sources, upstream state.
- [`docs/COMPATIBILITY.md`](docs/COMPATIBILITY.md) — USB modes, host and controller compatibility.
- [`docs/PC_ONLY_FEASIBILITY.md`](docs/PC_ONLY_FEASIBILITY.md) — exploit analysis and risks.
- [`docs/IOS_JAILBREAK.md`](docs/IOS_JAILBREAK.md) — Path B options and blockers.
- [`docs/RECOVERY.md`](docs/RECOVERY.md), [`docs/TESTING.md`](docs/TESTING.md), [`docs/HOST.md`](docs/HOST.md), [`docs/BOOT_CHAIN.md`](docs/BOOT_CHAIN.md), [`docs/RISKS.md`](docs/RISKS.md).

## Hard limits

- Every cold boot needs Wimbledon and the USB cable.
- No software-only (PC + USB only) A13 boot/install path exists today: the DWC2 `usbliter8` trigger needs sub-8-byte USB packets that PC host controllers cannot normally emit.
- The PC-only xHCI trigger is experimental until the physical-phone test passes. It compiles cleanly against pinned 7.0.0-38 headers but has never been loaded or run on hardware.
- Orchard's D79 hardware support is untested. Touch, Wi-Fi, storage, suspend and charging must be verified on the phone.
- Orchard lists GPU desktop, native display, audio, camera, charging and backlight as missing for D79.
- Erasing iOS removes the 26.5 installation. Apple now signs newer iOS builds; restoring iOS is not a return to 26.5.
- The Linux desktop is CPU-rendered and lightweight by design.
- Path B cannot keep iOS 26.5 on the tethered downgrade route.

## Sources

This work builds on the open-source Orchard Linux platform, Project Cascadia, the `usbliter8` SecureROM exploit research and the Alpine/XFCE/Onboard packages. See [`NOTICE`](NOTICE), [`docs/RESEARCH.md`](docs/RESEARCH.md) and `deps.lock`.

## License

Our source is MIT (`LICENSE`). Third-party components keep their own licenses; see `NOTICE` and `deps.lock`.
