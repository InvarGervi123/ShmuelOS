# ShmuelOS 0.1 Aero Edition

Debian 13 (Trixie) live desktop for AMD64 with X11, Xfce, and an Aero-inspired theme. The menu includes Computer and Linux Basics in English and Hebrew. Use Alt+Shift to switch between US and Hebrew keyboard layouts.

## Build

On a Debian 13 AMD64 machine with at least 15 GiB free, run:

```sh
sudo apt-get install live-build curl ca-certificates xorriso squashfs-tools apt-utils
sudo bash build.sh
```

The script creates a fresh working directory under `.build/` and puts the ISO and SHA-256 checksum in `dist/` after inspecting the image. The build uses a fixed theme revision and a configurable `SOURCE_DATE_EPOCH`. Debian mirrors receive package updates, so builds from different mirror states may produce different images.

## Release checks

- Boot the ISO in fresh BIOS and UEFI VMs with a disposable internal disk. Check the Xfce desktop, network, file manager, English and Hebrew lessons, and layout switching.
- Let the desktop settle for two minutes with no apps open. Calculate idle memory from `MemTotal - MemAvailable` in `/proc/meminfo` and record the result against the 300–500 MB target.
- In a live boot, check internal disk mounts with `lsblk` and swap with `swapon --show`. Verify the disposable disk hash before and after the live session. Live boot disables persistence and GPT automount, and Thunar volume management is disabled.
- Launch **Install ShmuelOS** manually, install to a disposable VM disk, eject the ISO, and verify the installed system boots.
- Boot a USB written from the hybrid ISO, or exercise the hybrid boot path in an emulator. Secure Boot is disabled for this image.
- Publish the tested ISO and matching checksum with a GitHub release tagged `v0.1`. GitHub provides source archives from the tag.

ISO target is under 1.5 GB. Validation rejects images at or above 2 GiB. GitHub Actions builds and checks the image structure, including BIOS and UEFI entries, hybrid metadata, and XZ SquashFS compression.

## Assets

Yam asset placeholders are under `config/includes.chroot/usr/share/shmuelos/yam/`. The desktop theme is based on [B00merang Windows 7, GPL-3.0](https://github.com/B00merang-Project/Windows-7/tree/943b5307b349d3526068be0fa32f7549ee37ab45). Its license travels with the redistributed theme files.
