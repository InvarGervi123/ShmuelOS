# ShmuelOS 0.2 Yam Edition

Debian 13 (Trixie) live desktop for AMD64 with X11, Xfce, and an Aero-inspired theme. The menu includes Computer and Linux Basics in English and Hebrew. Use Alt+Shift to switch between US and Hebrew keyboard layouts.

![ShmuelOS Xfce desktop with Yam Aero wallpaper and Yam menu button](docs/screenshots/xfce.png)

<details>
<summary>VirtualBox screenshots</summary>

| Boot menus | |
| --- | --- |
| ![BIOS boot menu with Yam](docs/screenshots/bios.png) | ![UEFI GRUB boot menu with Yam](docs/screenshots/uefi.png) |

| Startup and shutdown | |
| --- | --- |
| ![Yam Plymouth startup splash with animated loading dots](docs/screenshots/plymouth-startup.png) | ![Yam Plymouth shutdown splash](docs/screenshots/plymouth-shutdown.png) |

| Login and application menu | |
| --- | --- |
| ![LightDM login screen with Yam background and avatar](docs/screenshots/lightdm.png) | ![Xfce Whisker menu and Yam panel button](docs/screenshots/menu.png) |

| Notifications and alternative wallpaper | |
| --- | --- |
| ![Yam welcome notification and Aero notification styling](docs/screenshots/notification.png) | ![Yam Evening wallpaper](docs/screenshots/evening.png) |

</details>

The release ISO is 800 MiB (838,860,800 bytes). VirtualBox BIOS and UEFI both reached Xfce and logged in as the live user. In the BIOS test, the 2 GiB VM used 470 MiB (493 MB) at idle, calculated from `MemTotal - MemAvailable` before opening the reporting terminal.

## Build

On a Debian 13 AMD64 machine with at least 15 GiB free, run:

```sh
sudo apt-get install live-build curl ca-certificates xorriso squashfs-tools apt-utils initramfs-tools-core
sudo bash build.sh
```

The script creates a fresh working directory under `.build/` and puts the ISO and SHA-256 checksum in `dist/` after inspecting the image. The build uses a fixed theme revision and a configurable `SOURCE_DATE_EPOCH`. Debian mirrors receive package updates, so builds from different mirror states may produce different images.

## Release checks

- Boot the ISO in fresh BIOS and UEFI VMs with a disposable internal disk. Check the Xfce desktop, network, file manager, English and Hebrew lessons, and layout switching.
- Let the desktop settle for two minutes with no apps open. Calculate idle memory from `MemTotal - MemAvailable` in `/proc/meminfo` and record the result against the 300–500 MB target.
- In a live boot, check internal disk mounts with `lsblk` and swap with `cat /proc/swaps`. Verify the disposable disk hash before and after the live session. Live boot disables persistence and GPT automount, and Thunar volume management is disabled.
- Launch **Install ShmuelOS** manually, install to a disposable VM disk, eject the ISO, and verify the installed system boots.
- Boot a USB written from the hybrid ISO, or exercise the hybrid boot path in an emulator. Secure Boot is disabled for this image.
- Publish the tested ISO and matching checksum with a GitHub release tagged `v0.2`. GitHub provides source archives from the tag.

ISO target is under 1.5 GB. Validation rejects images at or above 2 GiB. GitHub Actions builds and checks the image structure, including BIOS and UEFI entries, hybrid metadata, and XZ SquashFS compression.

## Assets

Yam artwork is bundled under `config/includes.chroot/usr/share/shmuelos/yam/`. The desktop theme is based on [B00merang Windows 7, GPL-3.0](https://github.com/B00merang-Project/Windows-7/tree/943b5307b349d3526068be0fa32f7549ee37ab45). Its license travels with the redistributed theme files.

Yam Aero and Yam Evening are available in Xfce Desktop Settings. The LightDM greeter uses a separate Yam portrait. The Whisker menu uses the Yam badge, and Xfce notifications use an Aero theme with a Yam welcome message once per session. Plymouth uses the Yam artwork and animated loading dots during boot and shutdown. The failsafe boot entry retains console output for troubleshooting.

The artwork is generated from the supplied Yam archive with Pillow. To regenerate it, run `python tools/prepare-yam-art.py /path/to/yam_dead.zip /path/to/regular-sans-font.ttf`. The ISO build uses the committed artwork and has no Pillow dependency.

For visual release validation, check both boot menus, the Plymouth animation on startup and shutdown, the LightDM greeter (log out or use the live boot parameter `noautologin`), the Yam menu, both wallpapers, and the welcome notification. Also run the live, language, installation, and size checks above.