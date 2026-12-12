#!/bin/bash
set -euo pipefail
iso=$1
bytes=$(stat -c %s "$iso")
printf 'ISO size: %s bytes\n' "$bytes"
(( bytes < 2147483648 )) || { echo 'ISO exceeds hard size limit.' >&2; exit 1; }
if (( bytes >= 1500000000 )); then echo 'ISO exceeds the 1.5 GB target.' >&2; fi
report=$(xorriso -indev "$iso" -report_el_torito plain -report_system_area plain 2>&1)
grep -Eq 'El Torito boot img.*BIOS.* y ' <<< "$report"
grep -Eq 'El Torito boot img.*UEFI.* y ' <<< "$report"
grep -Eq 'System area summary:.*(MBR|GPT)' <<< "$report"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
xorriso -osirrox on -indev "$iso" \
    -extract /live/filesystem.squashfs "$tmp/root.squashfs" \
    -extract /live/initrd.img "$tmp/initrd.img" \
    -extract /isolinux/splash.png "$tmp/bios.png" \
    -extract /boot/grub/splash.png "$tmp/uefi.png"
unsquashfs -s "$tmp/root.squashfs" | grep -x 'Compression xz'
release=$(unsquashfs -cat "$tmp/root.squashfs" usr/share/shmuelos/os-release)
grep -x 'ID=shmuelos' <<< "$release"
grep -x 'VERSION_ID="0.3"' <<< "$release"
# live-config skips account creation when this optional helper is absent.
unsquashfs -cat "$tmp/root.squashfs" usr/lib/user-setup/user-setup-apply >/dev/null
for asset in wallpapers/yam-aero.jpg wallpapers/yam-evening.jpg wallpapers/yam-login.jpg icons/yam.png; do
    unsquashfs -cat "$tmp/root.squashfs" "usr/share/shmuelos/yam/$asset" >/dev/null
done
lsinitramfs "$tmp/initrd.img" > "$tmp/initrd-files"
for asset in shmuelos-yam.plymouth watermark.png throbber-0001.png throbber-0030.png; do
    grep -Fx "usr/share/plymouth/themes/shmuelos-yam/$asset" "$tmp/initrd-files"
done
sounds=$(unsquashfs -ls "$tmp/root.squashfs" usr/share/shmuelos/yam/sounds)
count=$(grep -c '\.ogg$' <<< "$sounds")
[[ "$count" -eq 25 ]]
echo 'ISO structure, Yam branding and sound assets checks passed.'
