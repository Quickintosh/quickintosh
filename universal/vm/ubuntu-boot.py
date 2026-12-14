"""Extract the verified cloud image's own kernel for slow TCG guests."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def extract(image, dest):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        raw, boot = work/'disk.raw', work/'boot'
        subprocess.run(['qemu-img', 'convert', '-O', 'raw', image, raw], check=True)
        table = json.loads(subprocess.check_output(['sfdisk', '--json', raw]))['partitiontable']
        part, = [p for p in table['partitions'] if p['type'].upper() == 'BC13C2FF-59E6-4262-A352-B275FD6F7172']
        sector = table['sectorsize']
        subprocess.run(['dd', 'if='+str(raw), 'of='+str(boot), 'bs=1M', 'conv=sparse',
                        f"skip={part['start']*sector}B", f"count={part['size']*sector}B",
                        'status=none'], check=True)
        files = subprocess.check_output(['debugfs', '-R', 'ls /', boot], text=True)
        version, = re.findall(r'vmlinuz-([0-9.-]+generic)', files)
        for src, target in [('vmlinuz', 'kernel'), ('initrd.img', 'initrd')]:
            subprocess.run(['debugfs', '-R', f'dump /{src}-{version} {target}', boot], cwd=work, check=True)
            if (work/target).stat().st_size < 1024*1024:
                raise ValueError(target)
            shutil.move(work/target, dest/target)


if __name__ == '__main__':
    extract(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
