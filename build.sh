#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
src=$PWD
. /etc/os-release
[[ "$ID" == debian && "$VERSION_CODENAME" == trixie && $(dpkg --print-architecture) == amd64 ]] || {
    echo 'Use a Debian 13 amd64 build host.' >&2
    exit 1
}
[[ $EUID == 0 ]] || { echo 'Run with sudo bash build.sh.' >&2; exit 1; }
export LC_ALL=C TZ=UTC
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1764633600}
mkdir -p .build dist
exec 9>"$src/.build/build.lock"
flock -n 9 || { echo 'Another build is active.' >&2; exit 1; }
cache_source=${SHMUELOS_BUILD_CACHE:-}
if [[ -n "$cache_source" ]]; then
    [[ -d "$cache_source/bootstrap" ]] || {
        echo "No live-build bootstrap cache found at $cache_source" >&2
        exit 1
    }
    cache_source=$(realpath -- "$cache_source")
fi
work=$(mktemp -d "$src/.build/live.XXXXXXXX")
if [[ -n "$cache_source" ]]; then
    mkdir "$work/cache"
    cp -a --reflink=auto -- "$cache_source/bootstrap" "$work/cache/"
    for cache in "$cache_source"/packages.*; do
        [[ -d "$cache" ]] || continue
        cp -a --reflink=auto -- "$cache" "$work/cache/"
    done
fi
printf 'Build directory: %s\n' "$work"
cd "$work"
lb config --ignore-system-defaults --mode debian --distribution trixie \
    --architectures amd64 --binary-images iso-hybrid --bootloaders 'syslinux grub-efi' \
    --uefi-secure-boot disable --debian-installer none \
    --archive-areas 'main non-free-firmware' --firmware-chroot false --firmware-binary false \
    --apt-recommends false --chroot-filesystem squashfs --chroot-squashfs-compression-type xz \
    --memtest none --iso-application 'ShmuelOS 0.3 Sound Edition' --iso-publisher ShmuelOS \
    --iso-volume SHMUELOS_03_SOUND --bootappend-live \
    'boot=live components quiet splash nopersistence systemd.gpt_auto=0 rd.systemd.gpt_auto=0 hostname=shmuelos username=yam user-fullname=ShmuelOS locales=en_US.UTF-8,he_IL.UTF-8 keyboard-layouts=us,il keyboard-options=grp:alt_shift_toggle' \
    --bootappend-live-failsafe \
    'boot=live components nopersistence systemd.gpt_auto=0 rd.systemd.gpt_auto=0 hostname=shmuelos username=yam locales=en_US.UTF-8,he_IL.UTF-8 keyboard-layouts=us,il keyboard-options=grp:alt_shift_toggle nomodeset'
cp -a "$src/config/." config/
chmod +x config/hooks/live/*.hook.chroot config/includes.chroot/usr/local/bin/*
theme=943b5307b349d3526068be0fa32f7549ee37ab45
curl -fsSL --retry 3 "https://codeload.github.com/B00merang-Project/Windows-7/tar.gz/$theme" -o theme.tar.gz
theme_dir=config/includes.chroot/usr/share/themes/Shmuel-Aero
mkdir -p "$theme_dir"
tar -xf theme.tar.gz -C "$theme_dir" --strip-components=1 \
    "Windows-7-$theme/LICENSE" "Windows-7-$theme/gtk-2.0" \
    "Windows-7-$theme/gtk-3.0" "Windows-7-$theme/xfwm4"
lb build
iso=live-image-amd64.hybrid.iso
bash "$src/verify-iso.sh" "$iso"
name=ShmuelOS-0.3-Sound-amd64.iso
install -m 0644 "$iso" "$src/dist/$name"
cd "$src/dist"
sha256sum "$name" > "$name.sha256"
printf 'Built %s/%s\n' "$PWD" "$name"
