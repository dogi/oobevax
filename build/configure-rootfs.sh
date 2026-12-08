#!/bin/bash
# Turn a debootstrapped Debian trixie tree into the oobevax live system.
set -euo pipefail
R=$(realpath "$1"); SRC=$(realpath "$(dirname "$0")/..")

install -Dm755 "$SRC/src/oobevax"            "$R/usr/local/sbin/oobevax"
install -Dm755 "$SRC/src/oobevax-merge.py"   "$R/usr/lib/oobevax/oobevax-merge.py"
install -Dm644 "$SRC/art/success.png"        "$R/usr/share/oobevax/success.png"

cat >"$R/etc/systemd/system/oobevax.service" <<'EOF'
[Unit]
Description=oobevax local account vaccine
After=systemd-udev-settle.service local-fs.target systemd-user-sessions.service
Wants=systemd-udev-settle.service
Conflicts=getty@tty1.service
Before=getty@tty1.service

[Service]
Type=idle
ExecStart=/usr/local/sbin/oobevax
StandardInput=tty
StandardOutput=tty
StandardError=journal
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
Environment=TERM=linux LANG=C.UTF-8

[Install]
WantedBy=multi-user.target
EOF
ln -sf /etc/systemd/system/oobevax.service "$R/etc/systemd/system/multi-user.target.wants/oobevax.service"

# tty2: root shell for the curious (Alt+F2)
mkdir -p "$R/etc/systemd/system/getty@tty2.service.d"
cat >"$R/etc/systemd/system/getty@tty2.service.d/autologin.conf" <<'EOF'
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin root --noclear %I $TERM
EOF
ln -sf /lib/systemd/system/getty@.service "$R/etc/systemd/system/getty.target.wants/getty@tty2.service"

echo oobevax >"$R/etc/hostname"
printf '127.0.0.1 localhost\n127.0.1.1 oobevax\n' >"$R/etc/hosts"
: >"$R/etc/machine-id"
# quiet console
mkdir -p "$R/etc/sysctl.d"; echo 'kernel.printk = 3 4 1 3' >"$R/etc/sysctl.d/10-quiet.conf"
# no network needed at all
rm -f "$R/etc/systemd/system/multi-user.target.wants/"*network* 2>/dev/null || true

mount --bind /proc "$R/proc"; mount --bind /sys "$R/sys"; mount --bind /dev "$R/dev"
trap 'umount "$R/dev" "$R/sys" "$R/proc" 2>/dev/null || true' EXIT
chroot "$R" passwd -d root >/dev/null
chroot "$R" update-initramfs -u -k all >/dev/null 2>&1
grep -q live "$R"/boot/initrd.img-* 2>/dev/null || true
chroot "$R" apt-get clean
rm -rf "$R"/usr/share/doc/* "$R"/usr/share/man/* "$R"/usr/share/info/* "$R"/var/lib/apt/lists/* "$R"/var/cache/debconf/*-old
find "$R/usr/share/locale" -mindepth 1 -maxdepth 1 ! -name 'en*' ! -name 'de*' -exec rm -rf {} + 2>/dev/null || true
echo "rootfs configured"
