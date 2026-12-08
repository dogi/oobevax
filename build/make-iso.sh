#!/bin/bash
# Build oobevax.iso from a configured rootfs. UEFI only, Secure Boot via Debian's signed shim+grub.
set -euo pipefail
R=$(realpath "$1"); OUT=$(realpath -m "$2"); WORK=$(mktemp -d)
ISO="$WORK/iso"; mkdir -p "$ISO/live" "$ISO/boot/grub/x86_64-efi" "$ISO/.disk"

KVER=$(ls "$R/boot" | sed -n 's/^vmlinuz-//p' | sort -V | tail -1)
cp "$R/boot/vmlinuz-$KVER"    "$ISO/live/vmlinuz"
cp "$R/boot/initrd.img-$KVER" "$ISO/live/initrd.img"
echo "oobevax - local account vaccine for Windows (Debian trixie live)" >"$ISO/.disk/info"

mksquashfs "$R" "$ISO/live/filesystem.squashfs" -comp xz -Xbcj x86 -noappend -quiet \
  -e boot usr/lib/grub usr/share/grub usr/lib/shim

cat >"$ISO/boot/grub/grub.cfg" <<'EOF'
set timeout=3
set default=0
insmod all_video
insmod gfxterm
set menu_color_normal=white/blue
set menu_color_highlight=black/light-green
search --no-floppy --set=root --file /.disk/info

menuentry "oobevax: give Windows a local account" {
  linux /live/vmlinuz boot=live toram components quiet loglevel=3 nomodeset splash=off __TESTARGS__
  initrd /live/initrd.img
}
menuentry "oobevax: keep Windows privacy questions" {
  linux /live/vmlinuz boot=live toram components quiet loglevel=3 nomodeset oobevax.keepprivacy=1
  initrd /live/initrd.img
}
menuentry "oobevax: debug (verbose boot, serial console)" {
  linux /live/vmlinuz boot=live toram components nomodeset console=tty0 console=ttyS0,115200
  initrd /live/initrd.img
}
menuentry "Reboot" { reboot }
menuentry "UEFI firmware settings" { fwsetup }
EOF
# Signed grub looks in a few places depending on how it was started; cover them all.
sed -i "s|__TESTARGS__|${OOBEVAX_TESTARGS:-}|" "$ISO/boot/grub/grub.cfg"
cp "$ISO/boot/grub/grub.cfg" "$ISO/boot/grub/x86_64-efi/grub.cfg"

# ESP image: shim -> signed grub (CD variant, finds /.disk/info)
EFIIMG="$WORK/efi.img"
mkfs.vfat -C -n OOBEVAX-EFI "$EFIIMG" 8192 >/dev/null
mmd -i "$EFIIMG" ::/EFI ::/EFI/boot ::/EFI/debian
mcopy -i "$EFIIMG" "$R/usr/lib/shim/shimx64.efi.signed"                 ::/EFI/boot/bootx64.efi
mcopy -i "$EFIIMG" "$R/usr/lib/shim/mmx64.efi.signed"                   ::/EFI/boot/mmx64.efi
mcopy -i "$EFIIMG" "$R/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed" ::/EFI/boot/grubx64.efi
printf 'search --no-floppy --set=root --file /.disk/info\nset prefix=($root)/boot/grub\nconfigfile $prefix/grub.cfg\n' >"$WORK/stub.cfg"
mcopy -i "$EFIIMG" "$WORK/stub.cfg" ::/EFI/boot/grub.cfg
mcopy -i "$EFIIMG" "$WORK/stub.cfg" ::/EFI/debian/grub.cfg

# Same ESP tree inside the ISO filesystem, for tools that copy files (Rufus ISO mode, Ventoy, Windows)
mkdir -p "$ISO/EFI/boot" "$ISO/EFI/debian"
mcopy -i "$EFIIMG" ::/EFI/boot/bootx64.efi ::/EFI/boot/mmx64.efi ::/EFI/boot/grubx64.efi ::/EFI/boot/grub.cfg "$ISO/EFI/boot/"
cp "$WORK/stub.cfg" "$ISO/EFI/debian/grub.cfg"
cp "$EFIIMG" "$ISO/boot/grub/efi.img"

xorriso -as mkisofs -r -J -joliet-long -iso-level 3 -V OOBEVAX \
  -partition_offset 16 \
  -append_partition 2 0xef "$EFIIMG" -appended_part_as_gpt \
  -c boot/boot.cat \
  -e '--interval:appended_partition_2:all::' -no-emul-boot \
  -o "$OUT" "$ISO" 2>&1 | grep -vE '^xorriso : (UPDATE|NOTE)' || true
rm -rf "$WORK"
ls -la "$OUT"; sha256sum "$OUT"
