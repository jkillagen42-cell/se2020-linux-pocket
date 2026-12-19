# Boot chain and the PC-only gate

## Target

- iPhone SE 2020, `iPhone12,8`, board D79, A13/T8030
- Currently installed: iOS 26.5 (23F77)
- Desired: Orchard Minimal Alpine + XFCE + Onboard, with iOS erased only after
  the physical gates pass

## What Orchard provides

Orchard lists D79 as installable but its direct boot data is not hardware-tested.
Its A13 track is developed and tested on the iPhone 11 (N104), not this board.
The Orchard A13 route uses `usbliter8`.

The relevant Orchard facts are:

- The A13 boot method is `custom-dfu-recovery`; the entry is the `usbliter8`
  handler, then m1n1 and Linux.
- Orchard's board data for D79 names iOS 18.6.2 (22G100) as the boot firmware
  and iOS 17.7 (21H16) as the peripheral firmware; the installed iOS version
  itself is not the same as preserving it.
- Orchard can install Minimal Alpine to the internal storage.
- For D79 Orchard lists touch, Wi-Fi, NVMe read/write and suspend/resume as
  drivers that bind but are untested. GPU, native display, audio, camera,
  backlight and charging are missing or incomplete.

## The PC-only problem

A standard Mac or PC USB stack sends 8-byte USB Setup packets. The A13
`usbliter8` sequence needs undersized Setup transactions (4-byte DATA0 packets)
to drive the DWC2 controller's DMA pointer below its buffer. The published
`usbliter8` implementation therefore uses an RP2350 board as a programmable USB
host.

This repository implements a PC-only xHCI trigger:

1. Wimbledon enumerates or opens the controller in DFU.
2. The trigger takes over the xHCI controller and submits raw Setup Stage TRBs
   with a 4-byte transfer length, following the T8030 sequence.
3. The trigger leaves the phone in pwned DFU and returns the controller to Linux.
4. Orchard then sees the pwned device and boots the RAM payload or installer.

The trigger is in `pc-trigger/`. It is an implementation of the public
`usbliter8` T8030 sequence, not a claim that every xHCI controller accepts a
short Setup Stage TRB. The first physical test is the go/no-go gate.

## Gate order

1. **Pwned DFU** — the phone is in DFU; run the PC trigger; the serial string
   or `lsusb -v` must show `PWND:[usbliter8]` and `CPID:8030`. Do not erase if
   this fails.
2. **RAM boot** — `orchard run hardware-check`; touch, Wi-Fi and NVMe read must
   work. This writes nothing to internal storage.
3. **Disk-file boot** — install Alpine into a PC disk file and boot XFCE and
   Onboard. This tests the actual desktop without erasing the phone.
4. **Internal install** — erase iOS, install Alpine to internal storage, add
   XFCE and Onboard.
5. **Repeatability** — cold boot through the PC trigger, persistence, suspend and
   charging checks.

The exact D79 touch and Wi-Fi drivers may need fixes before step 4. Those fixes
belong in `docs/HOST.md` and `rootfs/`, not in the pwned-DFU handler.

## If a gate fails

- Pwned DFU fails: stop and report the xHCI controller, port and `dmesg` log.
  Do not substitute an RP2350 unless the user chooses to.
- RAM boot fails: boot from the phone's pwned DFU again; do not erase storage.
- Touch or Wi-Fi fails: fix the D79 driver or firmware recipe in a RAM boot.
- Desktop fails: fix the XFCE/Onboard configuration using the disk-file boot.
- Internal install fails: recovery instructions in `docs/RECOVERY.md` apply.
