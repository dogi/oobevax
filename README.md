# oobevax: a local-account vaccine for Windows

A boot stick for a **brand-new, never-set-up** Windows 11 PC. Boot it once and Windows' first-boot setup creates a normal local account instead of demanding a Microsoft account. Logging in then works offline, every time.

## What it does
1. Boots a tiny Debian trixie live system. It works with Secure Boot on (Debian's Microsoft-signed shim) and runs from RAM.
2. Finds the Windows partition, skipping the stick itself.
3. Refuses if Windows was already set up (registry `SystemSetupInProgress=0` or real user folders exist).
4. Finds the answer file Windows Setup will read (registry `UnattendFile`, `Panther\Unattend\`, `Panther\`, `Sysprep\`, root of the drive). It **merges** into an existing OEM file after backing it up as `*.oobevax-orig`, or creates `Windows\Panther\unattend.xml`.
5. Adds `HideOnlineAccountScreens`, `HideWirelessSetupInOOBE`, `HideEULAPage`, optionally `ProtectYourPC=3`, and a local admin.
6. Adds a first-logon command that restores the OEM file or deletes the new one, so the plaintext password doesn't stay on disk.
7. Shows a success picture for 10 s, asks you to pull the stick, and reboots as soon as it's gone.

## Use
- Write `oobevax.iso` to a USB stick with Rufus (DD or ISO mode), Ventoy, `dd`, or balenaEtcher.
- **Unplug Ethernet.** Boot the new PC from the stick (Minisforum: F7) and answer two questions: name and password.
- Boot menu extras: "keep Windows privacy questions", "debug" (serial console), "UEFI firmware settings". Alt+F2 gives a root shell.
- Kernel options for automation: `oobevax.auto=1 oobevax.user=NAME oobevax.password=PW oobevax.noreboot=1 oobevax.keepprivacy=1`.

## Won't work / limits
- **BitLocker already active** on the drive: Linux can't write into it, and the tool tells you to use Shift+F10 and copy the file in setup instead.
- **Already set up** Windows: use Settings > Accounts, or `net user`.
- Secure Boot needs the firmware to trust the "Microsoft 3rd-party UEFI CA" (most PCs do; some "secured-core" laptops don't). Otherwise enable it in the firmware or turn Secure Boot off for this one boot.
- Microsoft can change how setup reads answer files. The answer-file mechanism is the official enterprise deployment path, so it's the most durable route, but it's not a promise.

## Build (Debian/Ubuntu host, root)
`sudo ./build/build-all.sh` does everything below. Pushing a `v*` tag builds the ISO on GitHub Actions and attaches it to a release.
```
debootstrap --variant=minbase --include=linux-image-amd64,live-boot,systemd-sysv,udev,kmod,ntfs-3g,util-linux,libhivex-bin,python3,whiptail,fbi,ncurses-term,shim-signed,grub-efi-amd64-signed,grub-efi-amd64-bin,grub-pc-bin,dosfstools,kbd,console-setup-linux,procps,locales trixie rootfs http://deb.debian.org/debian
python3 art/make-success.py art/success.png      # needs python3-pil + DejaVu fonts
build/configure-rootfs.sh rootfs
build/make-iso.sh rootfs oobevax.iso              # needs xorriso mtools dosfstools squashfs-tools
```

## Tested (QEMU, NVMe "Windows" disk + USB stick)
- UEFI with **Secure Boot enforced** (OVMF with Microsoft keys): shim → GRUB → kernel → full run ✔
- OEM answer file present → merged, original backed up byte-identical ✔
- No answer file → new one created, self-deleting at first logon ✔
- Already-set-up Windows → refused, nothing written ✔
- Not yet tested: a real Windows 11 OOBE reading the file, and real Minisforum hardware.
