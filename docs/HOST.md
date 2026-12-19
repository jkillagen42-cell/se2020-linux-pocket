# Wimbledon host

Wimbledon is the Linux PC used to develop and boot this project.

Expected host:

- Zorin OS 18.2, Ubuntu 24.04.5 base, Linux 7.0 kernel
- AMD Ryzen 7 2700, 16 GB RAM
- NVIDIA RTX 2070 (not used as a target GPU; no GPU acceleration is promised)
- Internal root disk; the USB port used for the iPhone should be independent of it

## Setup

```sh
bash host/setup-wimbledon.sh
bash host/doctor.sh
```

`setup-wimbledon.sh` installs the host packages and the latest pinned Orchard
command. It is safe to run repeatedly. It never talks to the phone.

The setup includes:

- build tools, git, curl, Python 3, jq and shellcheck
- PCI and USB inspection tools
- DKMS and matching kernel headers for the PC trigger
- Podman and ARM64 binfmt support for Orchard's ARM64 build containers
- the Orchard CLI, pinned by `deps.lock`
- libimobiledevice tools and udev rules for backups and recovery
- a user-space `iwctl`/`iwd` dependency for the phone's Wi-Fi, when available

The script detects Zorin/Ubuntu and reports any package it cannot find. Do not
add a second kernel or buy a microcontroller to satisfy a missing package.

## USB controller check

The PC-only trigger needs a controller and port that can be taken over safely:

```sh
lspci -nnk | grep -A3 -i usb
lsusb -t
```

Prefer an xHCI controller that does not own the PC's boot disk. If only one
controller exists, the trigger is loaded non-interactively and hands the
controller back after the pwn attempt. A separate USB port or controller is more
comfortable for repeated tests.

The PC-only trigger is development code. Do not treat an xHCI build as proof
until the phone shows `PWND:[usbliter8]`.

## What the host must download

The setup script pins Orchard and the other tools in `deps.lock`. The device's
Apple firmware, IPSW, calibration and syscfg data are fetched from Apple's own
servers into the cache at run time. They are not committed to this repository.

Use:

```sh
orchard doctor
orchard devices
```

before touching the phone. `orchard devices` must show the D79 device in DFU or
pwned DFU; an ordinary `lsusb` listing alone is not a boot verification.
