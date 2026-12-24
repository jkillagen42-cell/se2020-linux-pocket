# PC-only feasibility of the A13 exploit (Path A gate 1)

Status: **EXPERIMENTAL — no verified PC-only success exists. A software-only
(PC + USB cable) install or boot method does not exist for iPhone SE 2020 today.**

## What the trigger is based on

| Part | Origin | Verification |
| --- | --- | --- |
| T8030 sequence and payload data (`pc-trigger/t8030_exploit.c`, `third_party/*_t8030.h`) | Public `usbliter8` research, pinned commit `479dbbf` in `deps.lock` | Payload headers match the pinned upstream files byte for byte (SHA-256 checked 2026-12-21). Payload sizes, payload math and every exploit buffer bound pass host tests. Never run on a phone by this project. |
| xHCI transport (`pc-trigger/xhci_short.c`, `pc-trigger/payload_math.h`) | Written for this repository | Compiles cleanly against isolated pinned 7.0.0-38 headers with `W=1` and 0 warnings. No hardware run. Not based on an independently verified xHCI implementation. |

## Why PC-only is structurally hard (2026-12-21 research)

- `usbliter8` abuses the Synopsys **DWC2** USB controller on the phone side: its
  Setup packet ring has 3 slots; the 4th packet rewinds the DMA write pointer by
  24 bytes, and undersized (<8-byte) Setup packets step the pointer backwards
  into a buffer underflow. SecureROM's DART misconfiguration lets that reach
  memory.
- The public README says the default Mac/PC USB stack cannot reach this bug, so
  an RP2350 board drives the USB D+/D− lines with PIO state machines and sends
  the malformed signalling directly. RP2040 is unstable and does **not** work
  for A13.
- Elcomsoft's comparison (2026-07-15): checkm8 “runs on a PC: YES”; usbliter8
  “runs on a PC: **NO**”, “runs with a USB controller: **NO**”, “runs with a
  custom USB implementation: YES”.
- The only named board-free research direction is speculative: hunting a
  host-reachable DFU protocol bug (length/state confusion) that a normal PC
  stack can deliver. Nothing has been found. No public PC-only xHCI
  implementation of usbliter8 exists.
- `checkm8` / `checkra1n` / `palera1n` cover A7–A11 only; A12/A13 are not
  vulnerable to checkm8. A jailbreak would not provide pwned DFU either.
- No paid service, Mac or cloud signing is needed for the exploit itself; the
  blocker is hardware (RP2350), not software or money. A free Apple ID is only
  used by Orchard's optional `dopamine` access route to resize iOS storage.

## The core technical question for this project's trigger

`usbliter8` needs USB Setup transactions shorter than the 8 bytes a standard
host sends (4-byte DATA0 packets). The PC-only approach asks whether an xHCI
host controller can be driven directly to emit equivalent short Setup Stage TRBs:

- A Setup Stage TRB carries an 8-byte setup packet. The module puts the 4
  transferred bytes in the first dword, sets a transfer length of 4, and sets
  the Immediate Data flag. Whether the controller sends a 4-byte transaction on
  the wire, or rejects the TRB, depends on the controller. Intel and ASMedia
  xHCI implementations differ in how they validate setup lengths. **This is the
  main unknown.**
- `reset_dma_buf` in the public sequence does a raw OUT/DATA1 step. The module
  approximates it with a lone Data Stage TRB with no Setup Stage. xHCI may
  reject that. This is an approximation, not an equivalent.
- `fcall_crazy_transfer` needs 4-byte and 8-byte setups interleaved. Each short
  setup is one event and one completion, so timing differs from the RP2350 PIO
  implementation. The 133 µs and 37 µs sleeps are kept from the public sequence.
- After the controller is re-initialised by the module, the phone's endpoint
  state must match what the sequence assumes. `reset_ep0` does Reset Device and
  Address Device. A plain bus reset or reopen, as the public PIO transport does,
  may not behave the same.

## Evidence that says "not demonstrated"

- No public, independently verified PC-only or xHCI-only A13 `usbliter8` success
  was found on 2026-12-21.
- The `usbliter8` authors explicitly state that the default PC USB stack cannot
  reach the bug; a standard USB controller enforces spec-compliant packets.
- `checkm8` does not cover A13, so no other PC-only bootrom route exists.
- Orchard's A13 path, Legacy-iOS-Kit, usbliter8-arctic, Liter8 and doublera1n all
  require an RP2350 board.
- On iOS 26.5 an A13 has no Orchard access route, so even the storage-install
  half is blocked for that route.

## Software-only options checked (summary)

| Class | Method | Available for D79 on 2026-12-21? |
| --- | --- | --- |
| PC + USB cable only | xHCI short-Setup trigger (`pc-trigger/`) | **No verified success; experimental only** |
| PC + USB cable only | Host-reachable DFU bug research | **None found** |
| PC + USB cable only | iOS 26.5 jailbreak (Dopamine/TrollStore/etc.) | **No** (26.5 not supported, and a jailbreak would not give pwned DFU) |
| PC + USB cable + cloud/Mac | Any hosted signing/service | **No** (signing is not the blocker) |
| Extra hardware | RP2350 board + Orchard / Legacy-iOS-Kit / Liter8 / arctic | Yes, but excluded by current rules |

## Risks if the trigger is run (needs explicit approval)

1. It unbinds `xhci_hcd` from the controller that owns the DFU device. Other USB
   devices on that controller (keyboard, mouse, disk, hub) disconnect while it
   runs. On Wimblton the phone is on the ASM1142 controller `0000:03:00.0`; check
   whether the boot disk or input devices share it before running.
2. A controller error can leave the controller without its driver until
   `modprobe xhci_pci` or a reboot.
3. A failed attempt can leave the phone in DFU. A reboot returns it to iOS.
   The module writes no flash and does not touch iOS data.
4. An unexpected success or partial write could confuse the SecureROM. The
   sequence is the public T8030 one, but xHCI timing and packet differences make
   this less controlled than the RP2350 path.

## Readiness checklist on Wimblton (all read-only except the last item)

1. `python3 launcher/diag.py` — confirm the phone shows `05ac:1227`, the
   controller is `0000:03:00.0`, and the other USB devices are not critical.
2. `bash scripts/kernel-build-env.sh --build` or `python3 launcher/diag.py
   --build-check` — confirm the payload test passes and the module builds
   against the running kernel headers (or the isolated pinned headers).
3. Run `bash scripts/qualify-wimbledon.sh` once for the full read-only report.
4. Back up the phone and confirm the latest signed IPSW is available
   (`docs/RECOVERY.md`).
5. Record the user's approval for the controller takeover.
6. Only then: `scripts/pwn.sh` (mode 0). Mode 2 (`SE2020_XHCI_MODE=2`) addresses
   the device without sending the sequence and is the lowest-risk first check.
7. Confirm `PWND:[usbliter8]` in `lsusb -v -d 05ac:1227`, then record
   `se2020-linux record pwned-dfu pass "..."`. If it is absent, record `fail`
   and stop. Do not erase iOS.

## If the PC-only trigger fails

The plan stops. The verified alternative is an RP2350 board and the
Legacy-iOS-Kit `usbliter8` flow, which the user has excluded for now because it
is additional hardware. Do not weaken the gate or skip the pwned-DFU gate.

See `docs/MODULE_AUDIT.md` for compile evidence and source audit findings.
