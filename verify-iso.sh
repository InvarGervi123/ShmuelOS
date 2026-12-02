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
xorriso -osirrox on -indev "$iso" -extract /live/filesystem.squashfs "$tmp/root.squashfs"
unsquashfs -s "$tmp/root.squashfs" | grep -x 'Compression xz'
unsquashfs -cat "$tmp/root.squashfs" usr/share/shmuelos/os-release | grep -x 'ID=shmuelos'
# live-config skips account creation when this optional helper is absent.
unsquashfs -cat "$tmp/root.squashfs" usr/lib/user-setup/user-setup-apply >/dev/null
echo 'ISO structure checks passed.'
