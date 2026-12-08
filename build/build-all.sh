#!/bin/bash
# One-shot build: ./build/build-all.sh [out.iso]   (run as root on Debian/Ubuntu)
set -euo pipefail
SRC=$(realpath "$(dirname "$0")/..")
OUT=$(realpath -m "${1:-$SRC/oobevax.iso}")
WORK=${WORK:-$SRC/.work}
mkdir -p "$WORK"

if [ ! -x "$WORK/rootfs/usr/bin/python3" ]; then
  debootstrap --variant=minbase \
    --include=linux-image-amd64,live-boot,systemd-sysv,udev,kmod,ntfs-3g,util-linux,libhivex-bin,python3,whiptail,fbi,ncurses-term,shim-signed,grub-efi-amd64-signed,grub-efi-amd64-bin,grub-pc-bin,dosfstools,kbd,console-setup-linux,procps,locales \
    trixie "$WORK/rootfs" http://deb.debian.org/debian
fi
python3 "$SRC/art/make-success.py" "$SRC/art/success.png"
bash "$SRC/build/configure-rootfs.sh" "$WORK/rootfs"
bash "$SRC/build/make-iso.sh" "$WORK/rootfs" "$OUT"
