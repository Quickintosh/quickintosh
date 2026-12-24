#!/usr/bin/env python3
"""Install Quickintosh in a fresh cloud VM, start its desktop, uninstall it, and prove the machine is back.

    vmtest.py DISTRO INSTALLER [--answers FILE] [--work DIR] [--keep] [--setup DIR] [--desktop NAME [--wizard]] [--login NAME]

DISTRO is one of IMAGES. INSTALLER is a rendered install.sh (a release's, or a development one with --setup).
Needs qemu-system-x86_64, qemu-img, xorriso or genisoimage, OVMF firmware, ssh, scp and /dev/kvm.
Exit status 0 only when the install worked, the desktop started by itself, and the uninstall left nothing:
no package, account, service, home file or system file that was not there before (the distribution's own
upgrades during the install aside). Screenshots and logs are written to the work folder.

--desktop first installs that desktop with its login screen (set to log the tester in, as people often do) and
installs Quickintosh in place of it: the desktop must be gone after the install and back, exactly, after the
uninstall. --wizard runs the installer inside that desktop's session, so the setup window opens and walks its
pages (saved to the work folder) before it presses Install. --login installs a login screen that signs the tester
in at boot (greetd, as Omarchy has it): Quickintosh must start from it, and its file come back exactly.
mint-27 has no cloud image: its disk is built once from the live ISO, in a throwaway Ubuntu VM."""
import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ARCH = 'https://geo.mirror.pkgbuild.com/images/latest/'
FEDORA = 'https://dl.fedoraproject.org/pub/fedora/linux/releases/{v}/Cloud/x86_64/images/'
UBUNTU = 'https://cloud-images.ubuntu.com/{c}/current/'
IMAGES = {
    'arch': (ARCH, r'Arch-Linux-x86_64-cloudimg\.qcow2', 'Arch-Linux-x86_64-cloudimg.qcow2.SHA256'),
    'fedora-45': (FEDORA.format(v=45), r'Fedora-Cloud-Base-Generic-45-[\d.]+\.x86_64\.qcow2', r'Fedora-Cloud-45-[\d.]+-x86_64-CHECKSUM'),
    'ubuntu-24.04': (UBUNTU.format(c='noble'), r'noble-server-cloudimg-amd64\.img', 'SHA256SUMS'),
    'ubuntu-26.04': (UBUNTU.format(c='resolute'), r'resolute-server-cloudimg-amd64\.img', 'SHA256SUMS'),
    # No cloud image: a disk is built from the live ISO (mint_disk), as Mint's installer copies it.
    'mint-27': ('https://mirrors.edge.kernel.org/linuxmint/stable/27/', r'linuxmint-27-cinnamon-64bit\.iso', 'sha256sum.txt'),
}
# A desktop as its own packages install it, its login screen, and that screen's automatic login.
GDM_AUTOLOGIN = '[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=tester\n'
SDDM_AUTOLOGIN = '[Autologin]\nUser=tester\nSession=plasma\n'
LIGHTDM_AUTOLOGIN = '[Seat:*]\nautologin-user=tester\nautologin-session=cinnamon\n'
DESKTOPS = {
    ('arch', 'gnome'): ('pacman -Syu --noconfirm --needed gnome-shell gdm gnome-session gnome-control-center nautilus gnome-console',
                        'gdm', '/etc/gdm/custom.conf', GDM_AUTOLOGIN, 'gnome-shell'),
    ('arch', 'kde'): ('pacman -Syu --noconfirm --needed plasma-desktop sddm konsole dolphin', 'sddm',
                      '/etc/sddm.conf.d/autologin.conf', SDDM_AUTOLOGIN, 'plasma-workspace'),
    ('fedora', 'gnome'): ('dnf install -y gnome-shell gdm gnome-session-wayland-session gnome-control-center nautilus ptyxis',
                          'gdm', '/etc/gdm/custom.conf', GDM_AUTOLOGIN, 'gnome-shell'),
    ('fedora', 'kde'): ('dnf install -y plasma-desktop plasma-workspace plasma-login-manager konsole dolphin', 'plasmalogin',
                        '/etc/plasmalogin.conf.d/autologin.conf', SDDM_AUTOLOGIN, 'plasma-workspace'),
    ('debian', 'gnome'): ('apt-get update; apt-get install -y ubuntu-desktop-minimal', 'gdm3', '/etc/gdm3/custom.conf', GDM_AUTOLOGIN,
                          'gnome-shell'),
    ('debian', 'kde'): ('apt-get update; apt-get install -y kde-plasma-desktop sddm', 'sddm', '/etc/sddm.conf.d/autologin.conf',
                        SDDM_AUTOLOGIN, 'plasma-workspace'),
    # Mint ships it; elsewhere Ubuntu's packages.
    ('debian', 'cinnamon'): ('dpkg -s mint-meta-cinnamon >/dev/null 2>&1 || { apt-get update; apt-get install -y '
                             'cinnamon-desktop-environment lightdm slick-greeter; }', 'lightdm',
                             '/etc/lightdm/lightdm.conf.d/70-autologin.conf', LIGHTDM_AUTOLOGIN, 'cinnamon'),
}
# A login screen without a desktop, as Omarchy has it: greetd signs the tester in at boot (Omarchy does so on an
# encrypted disk) into a text session, and agreety asks for the password after a sign-out.
LOGINS = {
    ('arch', 'greetd'): 'pacman -Syu --noconfirm --needed greetd greetd-agreety',
}
GREETD = '''[terminal]
vt = 1

[default_session]
command = "agreety --cmd /bin/bash"
user = "greeter"

[initial_session]
command = "/bin/bash -l"
user = "tester"
'''
# Each desktop's shell process. Its session may be Wayland (the setup window's display) or X11 (Cinnamon; Plasma's
# default on Ubuntu 24.04).
SHELLS = {'gnome': 'gnome-shell', 'kde': 'plasmashell', 'cinnamon': 'cinnamon'}
# What the old desktop writes once it is back and logs in again after the uninstall: its caches and session state.
# Only files that appear; anything changed or gone is still a problem. Default runs (no --desktop) judge these too.
DESKTOP_NOISE = {
    # Plasma 5 (Ubuntu 24.04) also keeps Bluetooth and keyboard state at the end of a session, and its GTK bridge
    # writes the window buttons for GTK apps.
    'kde': re.compile(r'^/home/tester/(\.cache/|\.local/share/(kactivitymanagerd|kded[56])/|\.local/share/kded[56]$'
                      r'|\.local/state/(plasma|wireplumber|kwin)(/|$)|\.config/bluedevilglobalrc$'
                      r'|\.config/gtk-[34]\.0/(assets(/|$)|window_decorations\.css$))'),
    'gnome': re.compile(r'^/home/tester/(\.cache/|\.local/share/(gnome-shell|tracker3|evolution|recently-used|gvfs-metadata)'
                        r'|\.local/state/wireplumber/|\.config/(pulse|dconf|ibus)/|\.config/(gnome-session|update-notifier)(/|$)|\.gvfs$'
                        r'|\.local/share/nautilus/tags/)'),
    'cinnamon': re.compile(r'^/home/tester/(\.cache/|\.local/share/(cinnamon|recently-used|gvfs-metadata|xorg)'
                           r'|\.local/state/wireplumber/|\.config/(pulse|dconf|ibus|cinnamon-session|caja|nemo)(/|$)|\.gvfs$'
                           r'|\.xsession-errors\.old$)'),  # Xsession keeps the last login's log as .old
}
FIRMWARE = ('/usr/share/edk2/x64/OVMF_CODE.4m.fd', '/usr/share/OVMF/OVMF_CODE_4M.fd', '/usr/share/OVMF/OVMF_CODE.fd',
            '/usr/share/edk2/ovmf/OVMF_CODE.fd', '/usr/share/qemu/OVMF.fd')
# Recorded in the VM before and after; compared on this side.
SNAPSHOT = r'''set -u
d=/var/tmp/qi-snap-$1; rm -rf "$d"; mkdir -p "$d"
# First: asking the user's systemd creates folders in the home, which the file list must already show.
runuser -u tester -- env XDG_RUNTIME_DIR=/run/user/1000 systemctl --user list-unit-files --state=enabled --no-legend 2>/dev/null \
  | awk '{print $1}' | sort >"$d/user-units"
if command -v pacman >/dev/null; then pacman -Q; elif command -v rpm >/dev/null; then rpm -qa --qf '%{NAME} %{VERSION}-%{RELEASE}\n'; \
else dpkg-query -W -f '${Package} ${Version}\n'; fi | sort >"$d/packages"
# Installed by the person rather than as a dependency: a reinstall that marks everything explicit is a trace too.
if command -v pacman >/dev/null; then pacman -Qeq; elif command -v dnf >/dev/null; then dnf repoquery --userinstalled \
  --queryformat '%{name}\n' 2>/dev/null; else apt-mark showmanual; fi | sort -u >"$d/explicit"
# dnf counts a group's packages as user-installed: its own reasons tell a group member from one installed by name.
if command -v dnf >/dev/null; then dnf repoquery --installed --queryformat '%{name} %{reason}\n' 2>/dev/null; fi | sort -u >"$d/reasons"
# Every packaged path with its package, in one query: an upgrade during the install moves files the comparison must
# not count as ours.
if command -v pacman >/dev/null; then pacman -Ql | awk '{n=$1; sub(/^[^ ]+ /, ""); sub(/\/$/, ""); print $0 "\t" n}'
elif command -v rpm >/dev/null; then rpm -qa --qf '[%{FILENAMES}\t%{=NAME}\n]'
else awk '{n=FILENAME; sub(/.*\//, "", n); sub(/\.list$/, "", n); sub(/:.*/, "", n); print $0 "\t" n}' /var/lib/dpkg/info/*.list; fi \
  2>/dev/null | gzip >"$d/owned.gz"
find / \( -path /proc -o -path /sys -o -path /dev -o -path /run -o -path /tmp -o -path /var/tmp -o -path /var/cache -o -path /var/log \
  -o -path /var/lib/pacman -o -path /var/lib/rpm -o -path /var/lib/dnf -o -path /var/lib/dpkg -o -path /var/lib/apt \
  -o -path /var/lib/systemd -o -path /var/lib/cloud -o -path /var/lib/selinux -o -path /boot -o -path /home/tester/.qi-test \) -prune -o -print \
  2>/dev/null | sort >"$d/files"
find /etc -xdev -type f -exec sha256sum {} + 2>/dev/null | sort -k2 >"$d/etc"
cut -d: -f1 /etc/passwd | sort >"$d/users"; cut -d: -f1 /etc/group | sort >"$d/groups"
semodule --list-modules=full 2>/dev/null | sort >"$d/selinux-modules"
systemctl list-unit-files --state=enabled --no-legend | awk '{print $1}' | sort >"$d/units"
# The person's look as desktops read it (theme, icons, fonts, window buttons); dconf reads its file, no session needed.
if command -v dconf >/dev/null; then for p in /org/gnome/desktop/interface/ /org/gnome/desktop/wm/preferences/; do
  runuser -u tester -- dconf dump "$p" 2>/dev/null | grep '=' | sed "s|^|$p|"; done; fi | sort >"$d/look"
tar -C "$d" -cf - .
'''
# Not the install's doing: the distribution's own bookkeeping, refreshed by any package transaction or by its
# timers (firmware metadata, the clock's drift file). A rebuilt
# SELinux policy binary differs even when nothing changed (seen on a fresh Fedora 45 with semodule -B alone).
NOISE = re.compile(r'^/etc/(\.updated|ld\.so\.cache|selinux/[^/]+/policy/policy\.\d+|(passwd|shadow|group|gshadow|subuid|subgid)-|pacman\.d/gnupg/.*|ssh/ssh_host_.*)$'
                   r'|^/etc/cups/subscriptions\.conf(\.O)?$|^/media/'  # cupsd's runtime state; disks the session mounted
                   r'|^/var/lib/lightdm/\.local/share/gvfs-metadata/'  # the greeter's own GVFS journal (renamed as it rotates)
                   # The daily timers (dpkg-db-backup's /var/backups, logrotate's state), when a run crosses midnight.
                   r'|^/var/(\.updated|crash|backups/|lib/logrotate/|lib/ucf/(hashfile|registry)\.\d'
                   r'|lib/(NetworkManager|dhcpcd|dhcp|polkit-1|private|machines|portables|sss|apport|PackageKit|swcatalog'
                   r'|ubuntu-advantage|command-not-found|update-notifier|fwupd|chrony)(/|$))'
                   r'|^/home/tester/(\.ssh|install\.sh|answers\.json|\.qi-test)(/|$)')


PACKAGE_PRESENT = ('f() { if command -v pacman >/dev/null; then pacman -Q "$1"; elif command -v rpm >/dev/null; then rpm -q "$1"; '
                   'else dpkg-query -W -f "\\${Status}" "$1" | grep -q "ok installed"; fi; }; f')
# While the setup window is up: the VM's real screen every 20 s (QMP), beside the window's own page images.
WIZARD_SCREENS = r'''
import json, socket, sys, time
qmp, work = sys.argv[1:]
for n in range(90):
    time.sleep(20)
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(qmp); f = s.makefile('rw'); f.readline()
            for m in ({'execute': 'qmp_capabilities'}, {'execute': 'send-key', 'arguments': {'keys': [{'type': 'qcode', 'data': 'shift'}]}},
                      {'execute': 'screendump', 'arguments': {'filename': f'{work}/wizard-screen-{n:02}.png', 'format': 'png'}}):
                f.write(json.dumps(m)+'\n'); f.flush(); f.readline()
    except OSError:
        pass
'''


def log(*args):
    print(time.strftime('%H:%M:%S'), *args, flush=True)


def fetch(url, path):
    request = urllib.request.Request(url, headers={'User-Agent': 'quickintosh-vmtest'})
    with urllib.request.urlopen(request, timeout=120) as response, open(path, 'wb') as out:
        shutil.copyfileobj(response, out, 1 << 20)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def image(distro, cache):
    base, pattern, sums = IMAGES[distro]
    request = urllib.request.Request(base, headers={'User-Agent': 'quickintosh-vmtest'})
    index = urllib.request.urlopen(request, timeout=60).read().decode(errors='replace')
    name = sorted(set(re.findall(r'href="(' + pattern + ')"', index)))[-1]
    sums_name = sorted(set(re.findall(r'href="(' + sums + ')"', index)))[-1] if '\\' in sums or '[' in sums else sums
    checksums = urllib.request.urlopen(urllib.request.Request(base+sums_name, headers={'User-Agent': 'quickintosh-vmtest'}),
                                       timeout=60).read().decode()
    found = re.search(r'(?m)^SHA256 \(' + re.escape(name) + r'\) = ([0-9a-f]{64})$', checksums) or \
        re.search(r'(?m)^([0-9a-f]{64})\s+\*?' + re.escape(name) + r'$', checksums)
    if not found:
        raise SystemExit(f'no checksum for {name}')
    path = cache/name
    if not path.exists() or sha256(path) != found.group(1):
        # Mirrors and runners' networks drop connections: a broken download is tried again before giving up.
        for attempt in range(3):
            log('download', base+name)
            try:
                fetch(base+name, path.with_suffix('.part'))
                if sha256(path.with_suffix('.part')) == found.group(1):
                    break
                log('checksum mismatch for', name)
            except OSError as error:
                log('download failed:', error)
            time.sleep(10)
        else:
            raise SystemExit(f'could not download {name} intact')
        path.with_suffix('.part').replace(path)
    if distro.startswith('mint-'):
        return mint_disk(path, found.group(1), cache)
    return path


# The live system as Mint's installer copies it to a disk (its squashfs), then what makes it a cloud VM: cloud-init,
# SSH, GRUB on EFI. Runs as root in a throwaway Ubuntu VM, the ISO and the new disk attached as vdc and vdb.
MINT_BUILD = r'''set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq squashfs-tools dosfstools parted >/dev/null
parted -s /dev/vdb mklabel gpt mkpart ESP fat32 1MiB 513MiB set 1 esp on mkpart root ext4 513MiB 100%
udevadm settle
mkfs.vfat -F32 -n EFI /dev/vdb1
mkfs.ext4 -q -L mintroot /dev/vdb2
mkdir -p /t /iso
mount /dev/vdb2 /t
mount -o ro /dev/vdc /iso
unsquashfs -q -f -d /t /iso/casper/filesystem.squashfs
mkdir -p /t/boot/efi
mount /dev/vdb1 /t/boot/efi
# The live system's kernel lives on the ISO, not always in the squashfs.
ls /t/boot/vmlinuz-* >/dev/null 2>&1 || cp /iso/casper/vmlinuz "/t/boot/vmlinuz-$(ls /t/lib/modules | head -1)"
cat >/t/etc/fstab <<FSTAB
UUID=$(blkid -s UUID -o value /dev/vdb2) / ext4 errors=remount-ro 0 1
UUID=$(blkid -s UUID -o value /dev/vdb1) /boot/efi vfat umask=0077 0 1
FSTAB
for d in dev dev/pts proc sys run; do mount --bind /$d /t/$d; done
rm -f /t/etc/resolv.conf; cp -L /etc/resolv.conf /t/etc/resolv.conf
chroot /t /bin/bash -eux <<'CHROOT'
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
# What the Mint installer removes from the live system.
apt-get purge -y -qq casper 'live-installer*' 'ubiquity*' 'live-boot*' 2>/dev/null || :
apt-get install -y -qq cloud-init openssh-server grub-efi-amd64 grub-efi-amd64-signed shim-signed >/dev/null
mkdir -p /etc/cloud/cloud.cfg.d
echo 'datasource_list: [NoCloud, None]' >/etc/cloud/cloud.cfg.d/90-datasource.cfg
# Mint keeps its own sources; cloud-init would write Ubuntu ones with Mint's codename, which do not exist.
printf 'apt:\n  preserve_sources_list: true\n' >/etc/cloud/cloud.cfg.d/91-keep-sources.cfg
systemctl enable ssh
update-initramfs -c -k all 2>/dev/null || update-initramfs -u -k all
# The signed GRUB looks for its config in EFI/ubuntu; the removable copy lets the firmware find it without NVRAM.
grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=ubuntu --no-nvram
grub-install --target=x86_64-efi --efi-directory=/boot/efi --removable --no-nvram
sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=1/; s/^GRUB_TIMEOUT_STYLE=.*/GRUB_TIMEOUT_STYLE=hidden/' /etc/default/grub
update-grub
apt-get clean
: >/etc/machine-id
rm -f /var/lib/dbus/machine-id /etc/ssh/ssh_host_*
CHROOT
rm -f /t/etc/resolv.conf; ln -s ../run/systemd/resolve/stub-resolv.conf /t/etc/resolv.conf
umount -R /t
sync
'''


def mint_disk(iso, digest, cache):
    """A bootable Mint disk from its live ISO, built once per ISO (named by its checksum)."""
    disk = cache/f'{iso.stem}-{digest[:12]}.qcow2'
    if disk.exists():
        return disk
    log('build', disk.name)
    part = disk.with_suffix('.part')
    subprocess.run(['qemu-img', 'create', '-q', '-f', 'qcow2', str(part), '40G'], check=True)
    work = cache/'mint-build'
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    vm = VM(work, image('ubuntu-26.04', cache), memory=3072, drives=[(part, 'qcow2', False), (iso, 'raw', True)])
    try:
        with open(work/'build.log', 'wb') as out:
            vm.ssh(f'sudo bash -c {quote(MINT_BUILD)}', stdout=out, stderr=subprocess.STDOUT, timeout=3600)
    except RuntimeError:
        raise SystemExit('the Mint disk did not build; see '+str(work/'build.log'))
    finally:
        vm.stop()
    part.replace(disk)
    shutil.rmtree(work, ignore_errors=True)
    return disk


class VM:
    def __init__(self, work, base, memory=6144, cpus=4, drives=()):
        self.work, self.port = work, free_port()
        self.key = work/'key'
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(self.key)], check=True)
        seed = work/'seed'
        seed.mkdir()
        (seed/'meta-data').write_text(f'instance-id: qi-{os.getpid()}\nlocal-hostname: qi-test\n')
        (seed/'user-data').write_text(f'''#cloud-config
users:
  - name: tester
    gecos: Test User
    shell: /bin/bash
    lock_passwd: false
    plain_text_passwd: tester
    sudo: "ALL=(ALL) NOPASSWD:ALL"
    ssh_authorized_keys: [{(work/"key.pub").read_text().strip()}]
growpart: {{mode: auto, devices: ['/']}}
''')
        tool = shutil.which('xorriso')
        command = [tool, '-as', 'mkisofs'] if tool else [shutil.which('genisoimage') or 'genisoimage']
        subprocess.run([*command, '-quiet', '-o', str(work/'seed.iso'), '-V', 'cidata', '-J', '-r', str(seed)], check=True)
        subprocess.run(['qemu-img', 'create', '-q', '-f', 'qcow2', '-F', 'qcow2', '-b', str(base), str(work/'disk.qcow2'), '80G'],
                       check=True)
        firmware = next(f for f in FIRMWARE if Path(f).exists())
        self.qmp = work/'qmp.sock'
        self.process = subprocess.Popen([
            'qemu-system-x86_64', '-enable-kvm', '-machine', 'q35', '-cpu', 'host', '-smp', str(cpus), '-m', str(memory),
            '-drive', f'if=pflash,format=raw,readonly=on,file={firmware}',
            '-drive', f'file={work/"disk.qcow2"},if=virtio,cache=unsafe',
            *[a for path, kind, ro in drives for a in ('-drive', f'file={path},if=virtio,format={kind}'+(',readonly=on' if ro else ''))],
            '-drive', f'file={work/"seed.iso"},media=cdrom',
            '-netdev', f'user,id=n,hostfwd=tcp:127.0.0.1:{self.port}-:22', '-device', 'virtio-net-pci,netdev=n',
            '-device', 'virtio-vga', '-display', 'none', '-serial', f'file:{work/"serial.log"}',
            '-qmp', f'unix:{self.qmp},server,nowait'], stdout=subprocess.DEVNULL, stderr=open(work/'qemu.log', 'w'))
        self.wait()

    def ssh(self, command, check=True, tty=False, timeout=None, **kw):
        args = ['ssh', '-q', '-i', str(self.key), '-p', str(self.port), '-o', 'StrictHostKeyChecking=no',
                '-o', 'UserKnownHostsFile=/dev/null', '-o', 'ConnectTimeout=5', '-o', 'ServerAliveInterval=30']
        result = subprocess.run(args + (['-tt'] if tty else []) + ['tester@127.0.0.1', command], timeout=timeout, **kw)
        if check and result.returncode:
            raise RuntimeError(f'{command!r} failed with {result.returncode}')
        return result

    def put(self, source, target):
        subprocess.run(['scp', '-q', '-i', str(self.key), '-P', str(self.port), '-o', 'StrictHostKeyChecking=no',
                        '-o', 'UserKnownHostsFile=/dev/null', str(source), f'tester@127.0.0.1:{target}'], check=True)

    def wait(self, limit=600):
        end = time.time()+limit
        while time.time() < end:
            if self.process.poll() is not None:
                raise SystemExit('qemu exited; see '+str(self.work/'qemu.log'))
            if self.ssh('cloud-init status --wait >/dev/null 2>&1; true', check=False, timeout=900,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                return
            time.sleep(3)
        raise SystemExit('the VM did not come up; see '+str(self.work/'serial.log'))

    def reboot(self, settle=60):
        self.ssh('sudo systemctl reboot', check=False, stderr=subprocess.DEVNULL)
        time.sleep(20)
        self.wait()
        time.sleep(settle)

    def session(self, desktop, limit=300):
        """The tester's graphical session of that desktop is up: its shell runs; returns its Wayland socket name (x11 on X11)."""
        end = time.time()+limit
        while time.time() < end:
            found = self.ssh(f'pgrep -u tester -x {SHELLS[desktop]} >/dev/null && cd /run/user/1000 && '
                             '{ for s in wayland-*; do [ -S "$s" ] && echo "$s" && exit; done; echo x11; }', check=False,
                             stdout=subprocess.PIPE, text=True).stdout.split()
            if found:
                # No lock screen in front of the setup window while Nix downloads.
                self.ssh(f'export WAYLAND_DISPLAY={found[0]} XDG_RUNTIME_DIR=/run/user/1000 '
                         'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus; '
                         'gsettings set org.gnome.desktop.screensaver lock-enabled false; '
                         'gsettings set org.gnome.desktop.session idle-delay 0; '
                         'kwriteconfig6 --file kscreenlockerrc --group Daemon --key Autolock false; '
                         'kwriteconfig6 --file kscreenlockerrc --group Daemon --key LockOnResume false; '
                         'loginctl unlock-sessions', check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(20)  # its own first-login work (initial setup windows, indexers)
                return found[0]
            time.sleep(5)
        return None

    def screenshot(self, path):
        with socket.socket(socket.AF_UNIX) as qmp:
            qmp.connect(str(self.qmp))
            stream = qmp.makefile('rw')
            stream.readline()
            # A key press wakes a screen the desktop blanked.
            for message in ({'execute': 'qmp_capabilities'}, {'execute': 'send-key', 'arguments': {'keys': [{'type': 'qcode', 'data': 'shift'}]}},
                            {'execute': 'screendump', 'arguments': {'filename': str(path), 'format': 'png'}}):
                stream.write(json.dumps(message)+'\n')
                stream.flush()
                stream.readline()

    def snapshot(self, tag):
        target = self.work/('snap-'+tag)
        target.mkdir()
        tar = self.ssh(f'sudo bash -c {quote(SNAPSHOT)} snap {tag}', stdout=subprocess.PIPE).stdout
        subprocess.run(['tar', '-x', '-C', str(target)], input=tar, check=True)
        return target

    def stop(self):
        self.process.terminate()
        try:
            self.process.wait(30)
        except subprocess.TimeoutExpired:
            self.process.kill()


def quote(text):
    return "'" + text.replace("'", "'\\''") + "'"


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def lines(folder, name):
    path = folder/name
    return set(path.read_text().splitlines()) if path.exists() else set()  # older snapshots lack newer lists


def owned(folder):
    """Path to the packages that own it, from the snapshot."""
    found = {}
    for line in gzip.decompress((folder/'owned.gz').read_bytes()).decode(errors='replace').splitlines():
        path, _, name = line.rpartition('\t')
        if path.startswith('/'):
            found.setdefault(os.path.normpath(path), set()).add(name)
    return found


def upgrade_paths(owners, upgraded):
    """Files of upgraded packages, and every folder above them: an upgrade adds or drops those itself."""
    paths = set()
    for path, names in owners.items():
        if names & upgraded:
            paths.add(path)
            parent = os.path.dirname(path)
            while parent not in paths and parent != '/':
                paths.add(parent)
                parent = os.path.dirname(parent)
    return paths


def compare(before, after, noise=None):
    """Every difference the install left behind, in words."""
    problems = []
    packages_before = dict(line.split(' ', 1) for line in lines(before, 'packages'))
    packages_after = dict(line.split(' ', 1) for line in lines(after, 'packages'))
    added = sorted(set(packages_after) - set(packages_before))
    removed = sorted(set(packages_before) - set(packages_after))
    upgraded = {name for name in packages_before if name in packages_after and packages_before[name] != packages_after[name]}
    if added:
        problems.append('packages left installed: '+' '.join(added))
    if removed:
        problems.append('packages missing: '+' '.join(removed))
    for name in ('users', 'groups', 'units', 'user-units', 'selinux-modules', 'explicit', 'reasons', 'look'):
        extra, gone = sorted(lines(after, name) - lines(before, name)), sorted(lines(before, name) - lines(after, name))
        if name in ('explicit', 'reasons'):
            # Packages that are no longer there at all are already reported above.
            extra = [n for n in extra if n.split(' ')[0] in packages_before]
            gone = [n for n in gone if n.split(' ')[0] in packages_after]
        if name in ('units', 'user-units') and extra and upgraded:
            # A new version enables its new units from its own folders. Units enabled by a link in /etc show up in the files.
            own = {os.path.basename(p) for p, names in owned(after).items() if names & upgraded and p.startswith('/usr/lib/systemd/')}
            extra = [n for n in extra if n not in own]
        if extra or gone:
            problems.append(f'{name}: +{extra[:40]} -{gone[:40]}')
    files_added = sorted(p for p in lines(after, 'files') - lines(before, 'files')
                         if not NOISE.match(p) and not (noise and noise.match(p)))
    files_gone = sorted(p for p in lines(before, 'files') - lines(after, 'files')
                        if not NOISE.match(p) and not (noise and noise.match(p)))
    sums_before = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in lines(before, 'etc')}
    sums_after = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in lines(after, 'etc')}
    changed = sorted(p for p in set(sums_before) & set(sums_after) if sums_before[p] != sums_after[p] and not NOISE.match(p))
    # A file of a package the distribution upgraded during the install is the upgrade's, not ours: new versions add
    # files and folders (translations), and the old versions' files go (Fedora's .build-id links).
    # Hooks of an upgraded package write unowned files into its new folders (depmod's indexes for a new kernel); they
    # go with its old folders.
    if upgraded:
        owners_before, owners_after = owned(before), owned(after)
        listed_before, listed_after = lines(before, 'files'), lines(after, 'files')
        new, old = upgrade_paths(owners_after, upgraded), upgrade_paths(owners_before, upgraded)
        new_folders = {p for p, names in owners_after.items() if names & upgraded and p not in listed_before}
        old_folders = {p for p, names in owners_before.items() if names & upgraded and p not in listed_after}
        files_added = [p for p in files_added if p not in new and os.path.dirname(p) not in new_folders]
        changed = [p for p in changed if p not in new]
        files_gone = [p for p in files_gone if p not in old and os.path.dirname(p) not in old_folders]
        if 'pcre2' in upgraded:
            # SELinux keeps its file contexts compiled with pcre2 too: a new pcre2 compiles the same text differently.
            changed = [p for p in changed if not (p.endswith('.bin') and '/contexts/files/' in p
                                                   and sums_before.get(p[:-4]) == sums_after.get(p[:-4]) is not None)]
    # Python's compiled copies of a package's own modules, made by its install script (py3compile) on the reinstall
    # where the distribution's image shipped none: the package's, and its removal takes them.
    if any('/__pycache__' in p for p in files_added):
        sources = {p for p in owned(after) if p.endswith('.py')}
        compiled = re.compile(r'^(.*)/__pycache__(?:/([^/]+?)\.cpython-\d+(?:\.opt-\d)?\.pyc)?$')
        def packaged(path):
            m = compiled.match(path)
            return bool(m) and (f'{m[1]}/{m[2]}.py' in sources if m[2] else any(s.startswith(m[1]+'/') for s in sources))
        files_added = [p for p in files_added if not packaged(p)]
    if files_added:
        problems.append('files left behind: '+' '.join(files_added[:40]))
    if files_gone:
        problems.append('files that disappeared: '+' '.join(files_gone[:40]))
    if changed:
        problems.append('system files still changed: '+' '.join(changed[:40]))
    return problems


def family(distro):
    return {'arch': 'arch', 'fedora': 'fedora'}.get(distro.split('-')[0], 'debian')


def add_login(vm, distro, login, work):
    """Install a login screen of its own (no desktop) that signs the tester in at boot."""
    log('install', login)
    script = (f'set -e; {LOGINS[family(distro), login]} </dev/null; install -Dm644 /dev/stdin /etc/greetd/config.toml <<"EOF"\n'
              f'{GREETD}EOF\nsystemctl enable greetd.service')
    with open(work/'login-install.log', 'wb') as out:
        vm.ssh(f'sudo bash -c {quote(script)}', stdout=out, stderr=subprocess.STDOUT, timeout=1800)
    vm.reboot(settle=20)


def add_desktop(vm, distro, desktop, work):
    """Install a desktop the way its packages do, log the tester in automatically, and boot into it."""
    install, manager, conf, autologin, _ = DESKTOPS[family(distro), desktop]
    log('install', desktop)
    # needrestart restarts the network and SSH under this very connection, which sometimes drops it; the VM reboots anyway.
    script = (f'set -e; export DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1; {install} </dev/null; '
              f'install -Dm644 /dev/stdin {conf} <<"EOF"\n{autologin}EOF\n'
              f'systemctl enable {manager}.service; systemctl set-default graphical.target')
    with open(work/'desktop-install.log', 'wb') as out:
        vm.ssh(f'sudo bash -c {quote(script)}', stdout=out, stderr=subprocess.STDOUT, timeout=5400)
    vm.reboot(settle=30)
    up = vm.wayland = vm.session(desktop)
    time.sleep(3)
    vm.screenshot(work/'desktop-before.png')
    if not up:
        with open(work/'desktop-session.log', 'wb') as out:
            vm.ssh(f'loginctl list-sessions; ls -la /run/user/1000; ps -eo user,cmd | grep -v "\\[" | tail -60; '
                   f'sudo journalctl -b --no-pager -u {manager} | tail -80; sudo journalctl -b --no-pager -p warning | tail -80',
                   check=False, stdout=out, stderr=subprocess.STDOUT)
        raise SystemExit(f'{desktop} did not log the tester in; see desktop-before.png and desktop-session.log')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('distro', choices=sorted(IMAGES))
    parser.add_argument('installer', type=Path)
    parser.add_argument('--answers', type=Path)
    parser.add_argument('--setup', type=Path, help='development setup folder (unpinned installers)')
    parser.add_argument('--work', type=Path, default=Path('vmtest-work'))
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache/quickintosh-vmtest')
    parser.add_argument('--keep', action='store_true', help='leave the VM running at the end')
    parser.add_argument('--memory', type=int, default=6144, help='VM memory in MiB (4096 fits beside a desktop)')
    parser.add_argument('--desktop', choices=sorted({d for _, d in DESKTOPS}), help='replace this desktop')
    parser.add_argument('--wizard', action='store_true', help='answer in the setup window, inside the desktop')
    parser.add_argument('--login', choices=sorted({l for _, l in LOGINS}), help='a login screen that signs in at boot (Omarchy\'s)')
    args = parser.parse_args()
    if args.wizard and not args.desktop:
        parser.error('--wizard needs --desktop: the window opens on a desktop')
    if args.desktop and (family(args.distro), args.desktop) not in DESKTOPS:
        parser.error(f'no {args.desktop} setup for {args.distro}')
    work = args.work.resolve()
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    args.cache.mkdir(parents=True, exist_ok=True)
    vm = VM(work, image(args.distro, args.cache), memory=args.memory)
    problems = []
    try:
        log('vm up on port', vm.port)
        # The first login starts the user's systemd manager, which makes folders of its own.
        vm.ssh('sleep 15', check=False)
        if args.login:
            add_login(vm, args.distro, args.login, work)
        if args.desktop:
            add_desktop(vm, args.distro, args.desktop, work)
        before = vm.snapshot('before')
        vm.put(args.installer, 'install.sh')
        default = {'desktop': 'replace', 'remove': [args.desktop]} if args.desktop else {'desktop': 'default'}
        answers = args.answers.read_text() if args.answers else json.dumps(dict(default, autologin=True))
        (work/'answers.json').write_text(answers)
        vm.put(work/'answers.json', 'answers.json')
        setup = ''
        if args.setup:
            # Links inside stay links (into /nix/store, realised by the installer); only a top link (result) is followed.
            subprocess.run(f'tar -C {quote(str(args.setup.resolve()))} -cf - . | ssh -q -i {quote(str(vm.key))} '
                           f'-p {vm.port} -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null tester@127.0.0.1 '
                           f"'mkdir -p .qi-test/setup && tar -C .qi-test/setup -xf -'", shell=True, check=True)
            setup = 'QUICKINTOSH_SETUP=$HOME/.qi-test/setup '
        log('install')
        started = time.time()
        if args.wizard and vm.wayland == 'x11':
            raise SystemExit(f'--wizard needs a Wayland session; {args.desktop} started on X11')
        if args.wizard:
            # As from a terminal in the desktop: its display, not SSH. The window's test hook picks Replace with
            # the first removable desktop and automatic login, saves each page, and presses Install.
            command = (f'env -u SSH_CONNECTION -u SSH_CLIENT -u SSH_TTY WAYLAND_DISPLAY={vm.wayland} XDG_RUNTIME_DIR=/run/user/1000 '
                       'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus QUICKINTOSH_WIZARD_SHOTS=$HOME/.qi-test/shots '
                       f'{setup}bash -c "mkdir -p \\$QUICKINTOSH_WIZARD_SHOTS; exec bash install.sh --yes"')
            screens = subprocess.Popen([sys.executable, '-c', WIZARD_SCREENS, str(vm.qmp), str(work)])
        else:
            command, screens = f'{setup}bash install.sh --yes --config answers.json', None
        with open(work/'install.log', 'wb') as out:
            code = vm.ssh(command, check=False, tty=True, stdout=out, stderr=subprocess.STDOUT, timeout=7200).returncode
        if screens:
            screens.terminate()
            vm.ssh('tar -C .qi-test/shots -cf - .', check=False, stdout=open(work/'wizard-pages.tar', 'wb'))
            pages = subprocess.run(['tar', '-tf', str(work/'wizard-pages.tar')], stdout=subprocess.PIPE, text=True).stdout
            shown = sorted(p for p in pages.split() if p.endswith('.png'))
            log('wizard pages:', ' '.join(shown))
            if len(shown) < 6:
                problems.append(f'the setup window showed {len(shown)} of its 6 pages; see wizard-*.png')
        log(f'install exit {code} after {int(time.time()-started)} s')
        vm.ssh("cat .local/share/quickintosh/builds/install.log", check=False,
               stdout=open(work/'install-detail.log', 'wb'), stderr=subprocess.DEVNULL)
        if code:
            problems.append(f'install failed with {code}; see install.log')
            raise StopIteration
        vm.reboot(settle=90)
        vm.screenshot(work/'desktop.png')
        running = vm.ssh('pgrep -u tester -f "[r]untime/bin/Hyprland"', check=False, stdout=subprocess.DEVNULL).returncode == 0
        log('desktop running:', running)
        if args.desktop:
            package = DESKTOPS[family(args.distro), args.desktop][4]
            if vm.ssh(f'{PACKAGE_PRESENT} {package}', check=False, stdout=subprocess.DEVNULL).returncode == 0:
                problems.append(f'{args.desktop} is still installed ({package}) after Replace')
        # Automatic login skips the greeter: logging out shows it, so the one LightDM is set to use must be there.
        # Unnamed, LightDM uses the default it was built with (Arch's: lightdm-gtk-greeter), which the config never shows.
        greeter = vm.ssh("if systemctl is-active -q lightdm; then n=$(sudo lightdm --show-config 2>&1 | sed -n 's/.*greeter-session=//p' "
                         "| tail -1); [ -z \"$n\" ] || [ -e /usr/share/xgreeters/$n.desktop ] || echo $n; fi",
                         check=False, stdout=subprocess.PIPE, text=True).stdout.split()
        if greeter:
            problems.append(f'the login screen has no greeter: LightDM is set to {greeter[0]}, which is not installed')
        if not running and json.loads(answers).get('desktop', 'default') != 'add':
            problems.append('Quickintosh did not start by itself after a restart; see desktop.png and login.log')
            vm.ssh('sudo tail -80 /var/log/lightdm/lightdm.log; sudo tail -40 /var/log/lightdm/seat0-greeter.log; '
                   'sudo journalctl -b --no-pager | grep -iE "lightdm|gdm|sddm|pam|avc|quickintosh" | tail -80; '
                   'sudo journalctl -b -p warning --no-pager | tail -40; sudo ls -la /etc/lightdm /etc/lightdm/lightdm.conf.d; '
                   'sudo cat /etc/pam.d/lightdm-autologin', check=False, stdout=open(work/'login.log', 'wb'), stderr=subprocess.STDOUT)
        # The screen-sharing portal once crashed on every exit (upstream #453): start and stop it in the session, the
        # crash check below sees a core if it comes back.
        portal = vm.ssh('systemctl --user start quickintosh-portal-hyprland.service && sleep 3 && '
                        'systemctl --user stop quickintosh-portal-hyprland.service', check=False, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL).returncode
        if running and portal:
            problems.append('the screen-sharing portal did not start in the session')
        log('uninstall')
        # A login made before the uninstall: if new logins break, this one still reports why.
        watcher = subprocess.Popen(['ssh', '-q', '-i', str(vm.key), '-p', str(vm.port), '-o', 'StrictHostKeyChecking=no',
                                    '-o', 'UserKnownHostsFile=/dev/null', 'tester@127.0.0.1',
                                    'sleep 20; while pgrep -f "[i]nstall.sh --uninstall" >/dev/null; do sleep 2; done; sleep 2; set -x; '
                                    'for b in /usr/bin/login /usr/lib/ssh/sshd-session /usr/lib/ssh/sshd-auth /usr/bin/sudo; do '
                                    'ldd $b | grep -i "not found"; done; ls -la /etc/pam.d /etc/shells; tail -3 /etc/passwd; '
                                    'ls -la /run/nologin /etc/nologin; sudo -n true && echo sudo-ok; '
                                    'sudo journalctl -b --no-pager --since "-20min" | grep -iE "sshd|pam|login|faillock|nologin|account" | tail -60; '
                                    'sudo ls -la /etc/pam.d; getent passwd tester; sudo getent shadow tester | cut -c1-30; '
                                    'id tester; sudo faillock --user tester'],
                                   stdout=open(work/'login-check.log', 'wb'), stderr=subprocess.STDOUT)
        with open(work/'uninstall.log', 'wb') as out:
            code = vm.ssh(f'{setup}bash install.sh --uninstall --yes', check=False, tty=True, stdout=out,
                          stderr=subprocess.STDOUT, timeout=3600).returncode
        if code:
            problems.append(f'uninstall failed with {code}; see uninstall.log')
        try:
            watcher.wait(120)
        except subprocess.TimeoutExpired:
            watcher.kill()
        detail = vm.ssh('sudo cat /tmp/quickintosh-uninstall.*/uninstall.log', check=False, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL).stdout
        (work/'uninstall-detail.log').write_bytes(detail)
        if vm.ssh('true', check=False, stderr=subprocess.DEVNULL).returncode:
            problems.append('nobody can log in after the uninstall (SSH refused); see login-check.log')
            vm.screenshot(work/'login-check.png')
        vm.reboot(settle=30)
        vm.screenshot(work/'after.png')
        problems += compare(before, vm.snapshot('after'), DESKTOP_NOISE.get(args.desktop))
        # Programs that dumped core (systemd-coredump) or left an apport report (Ubuntu, Mint).
        crashes = vm.ssh("sudo bash -c 'journalctl -F COREDUMP_EXE 2>/dev/null; ls /var/crash 2>/dev/null'",
                         check=False, stdout=subprocess.PIPE, text=True).stdout.split()
        if crashes:
            problems.append('programs crashed: '+' '.join(sorted(set(crashes))))
    except StopIteration:
        pass
    finally:
        if not args.keep:
            vm.stop()
    (work/'result.json').write_text(json.dumps({'distro': args.distro, 'problems': problems}, indent=1))
    for problem in problems:
        print('PROBLEM', problem)
    print('PASS' if not problems else 'FAIL', args.distro)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
