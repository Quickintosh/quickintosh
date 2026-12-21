#!/usr/bin/env python3
"""Install Quickintosh in a fresh cloud VM, start its desktop, uninstall it, and prove the machine is back.

    vmtest.py DISTRO INSTALLER [--answers FILE] [--work DIR] [--keep] [--setup DIR]

DISTRO is one of IMAGES. INSTALLER is a rendered install.sh (a release's, or a development one with --setup).
Needs qemu-system-x86_64, qemu-img, xorriso or genisoimage, OVMF firmware, ssh, scp and /dev/kvm.
Exit status 0 only when the install worked, the desktop started by itself, and the uninstall left nothing:
no package, account, service, home file or system file that was not there before (the distribution's own
upgrades during the install aside). Screenshots and logs are written to the work folder."""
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
tar -C "$d" -cf - .
'''
# Not the install's doing: the distribution's own bookkeeping, refreshed by any package transaction or by its
# timers (firmware metadata, the clock's drift file). A rebuilt
# SELinux policy binary differs even when nothing changed (seen on a fresh Fedora 45 with semodule -B alone).
NOISE = re.compile(r'^/etc/(\.updated|ld\.so\.cache|selinux/[^/]+/policy/policy\.\d+|(passwd|shadow|group|gshadow|subuid|subgid)-|pacman\.d/gnupg/.*|ssh/ssh_host_.*)$'
                   r'|^/var/(\.updated|crash|backups/(apt\.extended_states|aptitude\.pkgstates)\.\d|lib/ucf/hashfile\.\d'
                   r'|lib/(NetworkManager|dhcpcd|dhcp|polkit-1|private|machines|portables|sss|apport|PackageKit|swcatalog'
                   r'|ubuntu-advantage|command-not-found|update-notifier|fwupd|chrony)(/|$))'
                   r'|^/home/tester/(\.ssh|install\.sh|answers\.json|\.qi-test)(/|$)')


def log(*args):
    print(time.strftime('%H:%M:%S'), *args, flush=True)


def fetch(url, path):
    request = urllib.request.Request(url, headers={'User-Agent': 'quickintosh-vmtest'})
    with urllib.request.urlopen(request, timeout=120) as response, open(path, 'wb') as out:
        shutil.copyfileobj(response, out, 1 << 20)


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
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != found.group(1):
        log('download', base+name)
        fetch(base+name, path.with_suffix('.part'))
        if hashlib.sha256(path.with_suffix('.part').read_bytes()).hexdigest() != found.group(1):
            raise SystemExit(f'checksum mismatch for {name}')
        path.with_suffix('.part').replace(path)
    return path


class VM:
    def __init__(self, work, base, memory=6144, cpus=4):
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
            '-drive', f'file={work/"disk.qcow2"},if=virtio,cache=unsafe', '-drive', f'file={work/"seed.iso"},media=cdrom',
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

    def screenshot(self, path):
        with socket.socket(socket.AF_UNIX) as qmp:
            qmp.connect(str(self.qmp))
            stream = qmp.makefile('rw')
            stream.readline()
            for message in ({'execute': 'qmp_capabilities'},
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
    return set((folder/name).read_text().splitlines())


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


def compare(before, after):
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
    for name in ('users', 'groups', 'units', 'user-units', 'selinux-modules'):
        extra, gone = sorted(lines(after, name) - lines(before, name)), sorted(lines(before, name) - lines(after, name))
        if extra or gone:
            problems.append(f'{name}: +{extra} -{gone}')
    files_added = sorted(p for p in lines(after, 'files') - lines(before, 'files') if not NOISE.match(p))
    files_gone = sorted(p for p in lines(before, 'files') - lines(after, 'files') if not NOISE.match(p))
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
    if files_added:
        problems.append('files left behind: '+' '.join(files_added[:40]))
    if files_gone:
        problems.append('files that disappeared: '+' '.join(files_gone[:40]))
    if changed:
        problems.append('system files still changed: '+' '.join(changed[:40]))
    return problems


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
    args = parser.parse_args()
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
        before = vm.snapshot('before')
        vm.put(args.installer, 'install.sh')
        answers = args.answers.read_text() if args.answers else json.dumps({'desktop': 'default', 'autologin': True})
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
        with open(work/'install.log', 'wb') as out:
            code = vm.ssh(f'{setup}bash install.sh --yes --config answers.json', check=False, tty=True,
                          stdout=out, stderr=subprocess.STDOUT, timeout=7200).returncode
        log(f'install exit {code} after {int(time.time()-started)} s')
        if code:
            problems.append(f'install failed with {code}; see install.log')
            raise StopIteration
        vm.reboot(settle=90)
        vm.screenshot(work/'desktop.png')
        running = vm.ssh('pgrep -u tester -f "[r]untime/bin/Hyprland"', check=False, stdout=subprocess.DEVNULL).returncode == 0
        log('desktop running:', running)
        if not running and json.loads(answers).get('desktop', 'default') != 'add':
            problems.append('Quickintosh did not start by itself after a restart; see desktop.png')
        # The screen-sharing portal once crashed on every exit (upstream #453): start and stop it in the session, the
        # crash check below sees a core if it comes back.
        portal = vm.ssh('systemctl --user start quickintosh-portal-hyprland.service && sleep 3 && '
                        'systemctl --user stop quickintosh-portal-hyprland.service', check=False, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL).returncode
        if running and portal:
            problems.append('the screen-sharing portal did not start in the session')
        log('uninstall')
        with open(work/'uninstall.log', 'wb') as out:
            code = vm.ssh(f'{setup}bash install.sh --uninstall --yes', check=False, tty=True, stdout=out,
                          stderr=subprocess.STDOUT, timeout=3600).returncode
        if code:
            problems.append(f'uninstall failed with {code}; see uninstall.log')
        vm.ssh('cat /tmp/quickintosh-uninstall.*/uninstall.log', check=False, stdout=open(work/'uninstall-detail.log', 'wb'),
               stderr=subprocess.DEVNULL)
        vm.reboot(settle=30)
        vm.screenshot(work/'after.png')
        problems += compare(before, vm.snapshot('after'))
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
