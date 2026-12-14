"""Boot pinned live media directly, without graphical host interaction."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from image import image
from report import summarize

CONFIG = {
    'nixos': 'EFI/BOOT/grub.cfg',
    'linuxmint': 'boot/grub/grub.cfg',
    'fedora': 'boot/grub2/grub.cfg',
    'cachyos': 'boot/grub/grub.cfg',
    'endeavouros': 'loader/entries/archiso-x86_64-linux.conf',
}


def extract(iso, member, output=None):
    path = re.sub('/+', '/', member).lstrip('/')
    if not re.fullmatch(r'[A-Za-z0-9_./+-]+', path) or '..' in path.split('/'):
        raise ValueError(member)
    return subprocess.run(['7z', 'x', '-so', '-tiso', str(iso), path],
                          stdout=output or subprocess.PIPE, check=True).stdout


def boot_entry(target, config):
    if target == 'endeavouros':
        pairs = re.findall(r'^\s*(linux|initrd|options)\s+([^\n]+)', config, re.M)
        fields = dict(pairs)
        initrds = ' '.join(v for k, v in pairs if k == 'initrd')
        config = f"linux {fields['linux']} {fields['options']}\ninitrd {initrds}"
    entry = re.search(r'^\s*linux(?:efi)?\s+(\S+)[ \t]+([^\n]*)\n\s*initrd(?:efi)?[ \t]+([^\n]+)', config, re.M)
    if not entry:
        raise ValueError('Missing live kernel and initrd')
    kernel, cmd, initrd = entry.groups()
    kernel = kernel.removeprefix("($root)")
    initrd = initrd.replace("($root)/", "/")
    args = [s for s in cmd.split() if s not in {'quiet', 'splash', '${isoboot}', 'rhgb', '---', '--', 'rd.live.check', 'iso-scan/filename=${iso_path}'}]
    if '$' in ''.join([kernel, initrd, *args]):
        raise ValueError(f'Unresolved GRUB variables in {target} boot entry: {entry.group()}')
    return kernel, initrd.split(), args


def label_fedora(image, source):
    """Apply SELinux labels only to the private ext4 fixture, before boot."""
    for path in [source, *source.rglob('*')]:
        member = '/' if path == source else '/'+str(path.relative_to(source))
        if not re.fullmatch(r'/[a-zA-Z0-9._/-]*', member) or path.is_symlink():
            raise ValueError('Unexpected guest fixture path')
        kind = 'bin_t' if member in ('/run','/installer','/feed') else 'usr_t'
        label = f'system_u:object_r:{kind}:s0'
        subprocess.run(['debugfs', '-w', '-R', f'ea_set {member} security.selinux {label}', image],
                       check=True, capture_output=True)
        values = subprocess.check_output(['debugfs','-R',f'ea_list {member}',image],
                                         stderr=subprocess.PIPE, text=True)
        if f'"{label}"' not in values:
            raise ValueError(f'SELinux label missing on {member}')


def script(target, work, guest):
    source = work / 'test'
    source.mkdir()
    run = source / 'run'
    shell = '/run/current-system/sw/bin/bash' if target == 'nixos' else '/bin/bash'
    run.write_text(f'''#!{shell}
exec >/dev/ttyS0 2>&1
export PATH=/run/current-system/sw/bin:/usr/sbin:/usr/bin:/sbin:/bin
set -euo pipefail
trap 'echo QI_GUEST_EXIT=$?; sync' EXIT
cat /etc/os-release
test -d /mnt/qi
''' + guest.read_text() + '\necho QI_GUEST_SUCCESS\n')
    run.chmod(0o755)
    subprocess.run(['mkfs.ext4', '-q', '-F', '-L', 'QITEST', '-d', source, work/'seed', '16M'], check=True)


def boot(target, iso, payload, work, guest, log):
    kernel, initrds, args = boot_entry(target, extract(iso, CONFIG[target]).decode())
    for name, entries in [('kernel', [kernel]), ('initrd', initrds)]:
        with (work/name).open('wb') as out:
            for member in entries:
                before = out.tell()
                extract(iso, member, out)
                if out.tell() == before:
                    raise ValueError(f'Missing {member}')
    script(target, work, guest)
    if target == 'fedora':
        label_fedora(work/'seed', work/'test')
    args.extend(['console=ttyS0', 'loglevel=6', 'modprobe.blacklist=floppy', 'systemd.default_device_timeout_sec=600s',
                 'systemd.default_timeout_start_sec=600s', 'systemd.mask=display-manager.service',
                 'systemd.mount-extra=LABEL=QITEST:/mnt/test:ext4:ro',
                 'systemd.mount-extra=LABEL=QIPAYLOAD:/mnt/qi:ext4:ro'])
    if target in ('cachyos','endeavouros') and not os.access('/dev/kvm', os.W_OK):
        args = [a for a in args if not a.startswith('copytoram=')]
        args.extend(['copytoram=n','systemd.service_watchdogs=no'])
    if target in ('cachyos', 'endeavouros'):
        # A live image can pin default.target to multi-user.target. Select
        # the target generated for the read-only guest script explicitly.
        args.extend(['systemd.mask=systemd-time-wait-sync.service', 'modules_load=virtio_gpu',
                     'systemd.unit=kernel-command-line.target'])
    if target == 'linuxmint':
        args.extend(['noprompt', 'noeject'])
    if target != 'nixos':
        args.extend(['systemd.run=/mnt/test/run', 'systemd.run_success_action=poweroff',
                     'systemd.run_failure_action=poweroff'])
    kvm = os.access('/dev/kvm', os.W_OK)
    cpu = 'host' if kvm else 'max'
    # Keep the live squashfs available to shutdown services. Casper ejects
    # optical media even if the poweroff target still has outstanding reads.
    media = 'if=virtio' if target == 'linuxmint' else 'media=cdrom'
    memory = '2560' if target == 'linuxmint' else '3584'
    cmd = ['timeout', '5400' if target == 'fedora' and not kvm else '3000', 'qemu-system-x86_64', '-accel', 'kvm' if kvm else 'tcg',
           '-cpu', cpu, '-m', memory, '-smp', '2', '-display', 'none',
           '-serial', 'stdio', '-no-reboot', '-nic', 'none', '-vga', 'none', '-device', 'virtio-vga',
           '-smbios', 'type=1,serial=qi-disposable',
           '-kernel', 'kernel', '-initrd', 'initrd', '-append', ' '.join(args),
           '-drive', f'file={iso},{media},format=raw,readonly=on',
           '-drive', 'file=seed,if=virtio,format=raw,readonly=on',
           '-drive', f'file={payload},if=virtio,format=raw,readonly=on']
    clock = ''
    if target == 'fedora' and not kvm:
        # Under TCG the environment generators can exceed PID 1's alarm
        # during ISO reads. Count guest instructions for this diagnostic.
        clock = ' QI_VM_ICOUNT=0'
        cmd.extend(['-icount', 'shift=0,sleep=on', '-rtc', 'clock=vm'])
    with log.open('wb') as serial:
        accel = 'kvm' if kvm else 'tcg'
        serial.write(f"QI_VM_ACCEL={accel} QI_VM_CPU={cpu} QI_VM_OPTIONS={' '.join(args)}{clock}\n".encode())
        serial.flush()
        if target == 'nixos':
            # The minimal NixOS ISO mounts both extra disks but boots to its
            # automatic serial login. Send only to this child QEMU's UART.
            with subprocess.Popen(cmd, cwd=work, stdin=subprocess.PIPE, stdout=serial) as vm:
                while vm.poll() is None:
                    if b'nixos@nixos:~]$' in log.read_bytes()[-8192:]:
                        vm.stdin.write(b'sudo -n /mnt/test/run; sudo -n systemctl poweroff\n')
                        vm.stdin.flush()
                        break
                    time.sleep(2)
                if vm.wait():
                    raise subprocess.CalledProcessError(vm.returncode, cmd)
        else:
            subprocess.run(cmd, cwd=work, stdout=serial, check=True)
    text = log.read_text(errors='replace')
    if 'SQUASHFS error:' in text or 'I/O error, dev ' in text:
        raise RuntimeError('Read errors in live VM, inspect serial log')
    result = summarize(target, text)
    print(result)
    if not result['transactions_passed' if guest.name == 'transactions-guest.sh' else 'loader_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('target', choices=CONFIG)
    parser.add_argument('cache', type=Path)
    parser.add_argument('payload', type=Path)
    parser.add_argument('log', type=Path)
    parser.add_argument('--transactions', action='store_true')
    parser.add_argument('--guest', type=Path)
    opts = parser.parse_args()
    filename = 'transactions-guest.sh' if opts.transactions else 'loader-guest.sh'
    guest = opts.guest or Path(__file__).with_name(filename)
    if guest.name != filename:
        parser.error('unexpected guest script name')
    with tempfile.TemporaryDirectory() as temp:
        boot(opts.target, image(opts.target, opts.cache.resolve()), opts.payload.resolve(strict=True),
             Path(temp), guest, opts.log)
