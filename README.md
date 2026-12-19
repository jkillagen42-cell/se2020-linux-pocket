# iPhone SE 2020 Linux Pocket Computer

Turn an iPhone SE 2020 (`iPhone12,8`, D79, Apple A13/T8030) into a dedicated, tethered Linux pocket computer using only a Linux PC and a USB cable.

This repository is for **Wimbledon**, a Zorin OS 18.2 host (Ubuntu 24.04 base, Linux 7.0) with an AMD Ryzen 7 2700, 16 GB RAM and an NVIDIA RTX 2070. The RTX is not required by this board; the Linux desktop is CPU-rendered.

## Target

- **Phone:** iPhone SE (2020), `iPhone12,8`, board D79, A13/T8030, iOS 26.5.
- **Distribution:** Orchard + Minimal Alpine + XFCE + Onboard.
- **Orientation:** dedicated pocket computer; iOS is erased only after the gates pass.
- **Boot:** tethered on every cold boot to Wimbledon + USB. There is no untethered A13 boot here.
- **Hardware:** Linux PC + USB cable only. No RP2350, no Pico, no paid software.

## What is proven — and what is not

Nothing in this repository has been tested on a physical iPhone yet. Read [`STATUS.md`](STATUS.md) before using anything destructive.

The important open item is the boot entry. Orchard lists D79 as installable, but Orchard's A13 boot route uses `usbliter8`, and its exact D79 boot has not been tested. The published `usbliter8` implementation uses an RP2350. This repository builds a PC-only `usbliter8`-style trigger for the Linux PC.

The PC-only trigger is the first physical-phone gate:

1. It must leave the phone in **pwned DFU**: `PWND:[usbliter8]`.
2. A RAM boot must prove **touch**, **Wi-Fi** and **NVMe read**.
3. A disk-file desktop boot must prove **XFCE**, **Onboard**, touch and Wi-Fi without erasing iOS.
4. Only then does `scripts/install-internal.sh` erase iOS and install Linux to internal storage.

If the PC-only trigger does not pwn the phone, stop. Do not erase anything.

## Quick start on Wimbledon

```sh
git clone https://github.com/jkillagen42-cell/se2020-linux-pocket.git
cd se2020-linux-pocket
host/setup-wimbledon.sh
host/install-launcher.sh
se2020-linux
```

The launcher opens an action menu. It is not a compatibility checker: it builds and runs the host steps, drives the pwned-DFU gate, boots the RAM and disk-file tests, and gates the destructive install.

## Repository layout

```text
host/       Wimbledon/Zorin setup, dependency pins and host doctor
pc-trigger/ PC-only xHCI + usbliter8 T8030 source, payloads and tests
launcher/   simple terminal launcher and desktop entry
rootfs/     XFCE + Onboard configuration for the pocket desktop
scripts/    pwn, RAM, disk-file, install, launch, recovery and packaging
tests/      host-only unit tests and physical-phone test records
docs/       host, boot-chain, testing, recovery and risk notes
```

## Hard limits

- Every cold boot needs Wimbledon and the USB cable.
- The PC-only xHCI trigger is experimental until the physical-phone test passes.
- Orchard's D79 hardware support is untested. Touch, Wi-Fi, storage, suspend and charging must be verified on the phone.
- Orchard lists GPU desktop, native display, audio, camera, charging and backlight as missing for D79.
- Erasing iOS removes the 26.5 installation. Apple now signs newer iOS builds; restoring iOS is not a return to 26.5.
- The Linux desktop is CPU-rendered and lightweight by design.

## Sources

This work builds on the open-source Orchard Linux platform, Project Cascadia, the `usbliter8` SecureROM exploit research and the Alpine/XFCE/Onboard packages. See [`NOTICE`](NOTICE) and the per-component notices.

## License

Our source is MIT (`LICENSE`). Third-party components keep their own licenses; see `NOTICE` and `deps.lock`.
