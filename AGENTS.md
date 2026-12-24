# AGENTS.md — rules for automated agents

Read this before changing anything in this repository.

## What this project is

The objective is the most reliable, functional and independently usable
operating system for an iPhone SE 2020 (`iPhone12,8`, D79, A13/T8030). No OS or
desktop is fixed. Two paths are kept separate:

- **Path A** — native Linux (Orchard + Minimal Alpine / Omarchy A). Documented
  in `docs/OS_OPTIONS.md`, `docs/BOOT_CHAIN.md`, `docs/PC_ONLY_FEASIBILITY.md`.
- **Path B** — retain iOS, downgrade and jailbreak research. Documented in
  `docs/IOS_JAILBREAK.md`, `docs/RESEARCH.md`.

Both prioritise a PC-only solution with no extra purchased hardware. Never
artificially restrict the project to Linux if another OS has better verified
compatibility, and never claim an OS works without evidence.

## Hard rules

1. **Do not erase, restore, downgrade, jailbreak, flash or modify the physical
   iPhone without the user's explicit approval.** Reading sysfs is allowed.
2. **Do not load experimental kernel modules, reset USB controllers or transmit
   exploit payloads without presenting the risks and getting approval.**
3. **Do not bypass Activation Lock, iCloud lock or ownership protections.**
4. **Do not weaken safety gates** in `launcher/gates.py` or `launcher/state.py`
   to make tests pass. A pass still needs every prerequisite gate to have passed.
5. **Do not fabricate hardware results.** Unit tests, a fake sysfs tree, CI and
   a `lsusb` listing in iOS mode do not prove pwned DFU, touch, Wi-Fi, storage or
   desktop behaviour. Only a recorded observation counts.
6. Store the phone serial and ECID privately; redact them from logs. Diagnostics
   saved by the tools are redacted by default.
7. Do not commit Apple firmware, IPSW files or large caches. `state/`, `logs/`,
   `dist/`, `build/`, `*.ko`, `*.o` are ignored.
8. Do not claim a public PC-only `usbliter8` success exists. None is known.

## Status labels

Use these words exactly:

- `VERIFIED` — proven by a recorded observation (only "leave iOS untouched" is
  fully verified today).
- `HOST DEV COMPLETE` — implemented and checked on the host only.
- `EXPERIMENTAL` — implemented, not proven on hardware.
- `AWAITING PHYSICAL TEST` / `PHONE TEST REQUIRED` — needs the phone.
- `UNAVAILABLE` — blocked today by upstream or platform limits.
- `REQUIRES RP2350 HARDWARE` — the verified third-party route needs an RP2350.

## Layout and commands

- `launcher/gates.py` — gate definitions, install blockers. Do not edit without
  a strong reason, and keep all tests passing.
- `launcher/state.py` — results file `state/results.json` (gitignored).
- `launcher/se2020.py` — terminal menu and CLI (`menu`, `status`, `record`,
  `require-install`, `require-gate`, `next`, `doctor`, `diag`, `panel`, `guide`,
  `research`, `clear-state`).
- `launcher/diag.py` — read-only sysfs/tool diagnostics and simulated-device
  self-tests (`--self-test`). Keep it read-only; redact every USB serial/ECID.
- `launcher/panel.py` — local web panel. Keep it read-only toward the phone; no
  destructive action may be added. Local report writes go only under `logs/`.
- `launcher/qualify.py` — one-click read-only qualification report with recovery
  steps. Must never load a module, reset USB or write to the phone.
- `launcher/capabilities.py` — verified vs experimental split. Only physically
  recorded capabilities may be VERIFIED.
- `launcher/research.py` — researched facts with sources. Update only from
  sources with a date.
- `launcher/options.py` — OS candidates, scores, weights and ranking. Scores are
  evidence judgements, not hardware results. Keep `docs/OS_OPTIONS.md` and
  `launcher/capabilities.py` in sync with the computed ranking.
- `pc-trigger/` — kernel module and payload test. Never auto-load it.
- `scripts/`, `host/` — shell scripts; CI runs `shellcheck -x -S error`.
- `rootfs/` — phone desktop configuration, installed only over `orchard push`.

Checks:

```sh
python3 -m unittest discover -s tests/unit -v
make -C pc-trigger test-payload  # payload math, provenance sizes and bounds; no headers
make module-check                # rootless isolated headers + W=1 module compile; never loads
python3 -m py_compile launcher/*.py scripts/dfu-guide.py
python3 launcher/diag.py --self-test     # 20 simulated USB/device scenarios; no hardware
bash scripts/package-release.sh && (cd dist && sha256sum -c *.sha256)
python3 launcher/diag.py --device-only   # safe live check on Wimblton
bash scripts/qualify-wimbledon.sh        # one-click read-only qualification + recovery report
python3 launcher/se2020.py options       # OS ranking text
python3 launcher/se2020.py capabilities  # verified vs experimental split
```

## Upstream pins

`deps.lock` holds the pins. When you change a pin, update `NOTICE`,
`docs/RESEARCH.md` and the tests that depend on it. `usbliter8` has no
confirmed licence after the upstream repository removal; do not relicense
copied upstream source.
