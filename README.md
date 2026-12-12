# ShmuelOS 0.3 Sound Edition

Debian 13 (Trixie) live desktop for AMD64 with X11, Xfce, and an Aero-inspired theme. The menu includes Computer and Linux Basics in English and Hebrew. Use Alt+Shift to switch between US and Hebrew keyboard layouts.

![ShmuelOS Xfce desktop with Yam Aero wallpaper and Yam menu button](docs/screenshots/xfce.png)

<details>
<summary>VirtualBox screenshots from v0.2</summary>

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

The v0.2 release ISO is 800 MiB (838,860,800 bytes). VirtualBox BIOS and UEFI both reached Xfce and logged in as the live user. In the BIOS test, the 2 GiB VM used 470 MiB (493 MB) at idle, calculated from `MemTotal - MemAvailable` before opening the reporting terminal.

## Build

On a Debian 13 AMD64 machine with at least 15 GiB free, run:

```sh
sudo apt-get install live-build curl ca-certificates xorriso squashfs-tools apt-utils initramfs-tools-core
sudo bash build.sh
```

The script creates a fresh working directory under `.build/` and puts the ISO and SHA-256 checksum in `dist/` after inspecting the image. The build uses a fixed theme revision and a configurable `SOURCE_DATE_EPOCH`. Debian mirrors receive package updates, so builds from different mirror states may produce different images.

## Release checks

- Boot the ISO in fresh BIOS and UEFI VMs with a disposable internal disk. Check the Xfce desktop, network, file manager, English and Hebrew lessons, and layout switching.
- Let the desktop settle for two minutes with no apps open. Calculate idle memory from `MemTotal - MemAvailable` in `/proc/meminfo` and confirm it is below 500 MB.
- In a live boot, check internal disk mounts with `lsblk` and swap with `cat /proc/swaps`. Verify the disposable disk hash before and after the live session. Live boot disables persistence and GPT automount, and Thunar volume management is disabled.
- Launch **Install ShmuelOS** manually, install to a disposable VM disk, eject the ISO, and verify the installed system boots.
- Boot a USB written from the hybrid ISO, or exercise the hybrid boot path in an emulator. Secure Boot is disabled for this image.
- Publish the tested ISO and matching checksum with a GitHub release tagged `v0.3`. GitHub provides source archives from the tag.

ISO target is under 1.5 GB. Validation rejects images at or above 2 GiB. GitHub Actions builds and checks the image structure, including BIOS and UEFI entries, hybrid metadata, and XZ SquashFS compression.

## Assets

Yam artwork is bundled under `config/includes.chroot/usr/share/shmuelos/yam/`. The desktop theme is based on [B00merang Windows 7, GPL-3.0](https://github.com/B00merang-Project/Windows-7/tree/943b5307b349d3526068be0fa32f7549ee37ab45). Its license travels with the redistributed theme files.

Yam Aero and Yam Evening are available in Xfce Desktop Settings. The LightDM greeter uses a separate Yam portrait. The Whisker menu uses the Yam badge, and Xfce notifications use an Aero theme with a Yam welcome message once per session. Plymouth uses the Yam artwork and animated loading dots during boot and shutdown. The failsafe boot entry retains console output for troubleshooting.

The artwork is generated from the supplied Yam archive with Pillow. To regenerate it, run `python tools/prepare-yam-art.py /path/to/yam_dead.zip /path/to/regular-sans-font.ttf`. The ISO build uses the committed artwork and has no Pillow dependency.

For visual release validation, check both boot menus, the Plymouth animation on startup and shutdown, the LightDM greeter (log out or use the live boot parameter `noautologin`), the Yam menu, both wallpapers, and the welcome notification. Also run the live, language, installation, and size checks above.

## VirtualBox display troubleshooting

If VMSVGA prints `vmwgfx` errors about an unsupported hypervisor, shut down the VM and set **Display → Graphics Controller** to **VBoxVGA** with 3D acceleration off. VMSVGA emulates a VMware adapter. Linux 6.12 binds it to `vmwgfx`, whose x86 support check expects a VMware hypervisor. [Oracle VirtualBox graphics controllers](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/working-with-vms.html#settings-display) · [Linux 6.12 driver source](https://github.com/torvalds/linux/blob/v6.12/drivers/gpu/drm/vmwgfx/vmwgfx_drv.c)

On VirtualBox 7.2.22, VBoxVGA booted the v0.2 live image in BIOS and UEFI mode with Linux's `vboxvideo` driver. Xfce supported a manual switch to 1280×800 in UEFI mode. VBoxVGA provides 2D graphics. Use this setting for the VM itself.

## Yam sound effects

Open **Yam Sound Settings** to enable or disable automatic cues, set their volume, or preview any of the 25 recordings. The playback lock prevents Yam cues and previews from overlapping. Events are deduplicated, notification cues share a five-second cooldown, and replacement notifications are silent.

- Startup plays at the first graphical sign-in after boot. Sign-in has its own cue.
- Use **Yam Power Menu** for audible sign-out, suspend, restart, and shutdown. Resume, USB attach/detach, NetworkManager link state, UPower battery and charger changes, and Xfce screensaver activation/deactivation use system or desktop events. External suspend can freeze audio before its cue finishes.
- **Empty Trash with Yam** confirms deletion before emptying Trash and plays the cue on success.
- Programs can call `shmuelos-sound play EVENT` when they know an action succeeded, an application crashed, an installation completed, or a download finished. There is no system-wide detector for those events or for completion of Calamares. Their recordings remain available for preview.
- A VM without a battery, charger, or suspend support cannot validate those events end to end. Test them on a machine that exposes the corresponding devices.

The Hebrew filename, event ID, original MP3 SHA-256, and normalization gain are recorded in `config/includes.chroot/usr/share/shmuelos/yam/sounds/events.json`. The original ZIP stays intact. To regenerate the bundled mono Ogg Vorbis assets, run `python tools/prepare-sounds.py "/path/to/SHMUEL OS SFX.zip" /path/to/ffmpeg`.

### v0.3 sound event coverage

| Trigger | Events | Validation |
| --- | --- | --- |
| First graphical sign-in after boot and subsequent sign-ins | Startup, sign-in | Event routing checked on a session bus. |
| NetworkManager and virtual USB hotplug | Network connected/disconnected, USB connected/removed | Live VirtualBox tests captured non-silent output on link changes and on both USB transitions. |
| Desktop notifications | Normal and critical notifications | Live tests captured both cues. The suppress-sound hint produced silence. |
| Xfce screensaver and logind | Lock/unlock, external suspend and resume | The VM suspended, resumed into the lock screen, and unlocked. The sound capture did not isolate the resume or screen-lock cues. |
| UPower | Low and critical battery, charger connected/disconnected | No battery or AC transition was available in the test VM. |
| Yam Power Menu | Sign-out, sleep, restart, shutdown | Each menu route produced audio and dispatched the intended command to a test stub. Live sign-out, sign-in, suspend/resume, restart, and shutdown also completed in VirtualBox. |
| Empty Trash with Yam | Empty Trash | The recording passed playback testing. The explicit delete action was not exercised. |
| Explicit `shmuelos-sound play EVENT` integration | Action success, application crash, software installation complete, ShmuelOS installation complete, download complete | All cues passed preview playback. Each requires a caller that knows the action's outcome. |

The 0.3 candidate booted to Xfce in VirtualBox BIOS and UEFI modes. All 25 previews produced non-silent PCM on the virtual PipeWire output. The built ISO was 842,006,528 bytes (803 MiB). With 2 GiB assigned, the desktop used about 509 MB at idle in BIOS and 491 MB in UEFI, computed from `MemTotal - MemAvailable` before running the audio tests. A later BIOS spot check with a terminal open reported 487 MB. The measured range of 487–509 MB was accepted for this release. BIOS and UEFI were tested in VirtualBox. Physical USB boot and installation to disk were not exercised.
