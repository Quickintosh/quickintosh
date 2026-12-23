"""Printing and scanning are opt-in. Status reads must not activate CUPS."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlsplit

UNIT = 'quickintosh-cups.service'
ROOT = Path(os.environ.get('XDG_STATE_HOME', Path.home()/'.local/state'))/'quickintosh/printing'
SOCKET = Path(os.environ.get('XDG_RUNTIME_DIR', '/run/user/'+str(os.getuid())))/'quickintosh-cups/cups.sock'


def command(argv, timeout=12):
    return subprocess.run(argv, text=True, capture_output=True, errors='replace',
                          env=dict(os.environ, LC_ALL='C.UTF-8'), timeout=timeout)


def service():
    if SOCKET.is_socket() and command(['systemctl','--user','is-active',UNIT]).returncode == 0:
        return 'private', True
    status = command(['systemctl','show','cups.service','-p','LoadState','-p','ActiveState'])
    if 'LoadState=loaded' in status.stdout:
        return 'system', 'ActiveState=active' in status.stdout
    return 'private', False


def cups(tool, mode, *args):
    return command([tool, *(['-h',str(SOCKET)] if mode=='private' else []), *args], timeout=35)


def info():
    mode, active = service()
    data = dict(mode=mode, available=active, printers=[], default='', jobs=[],
                canStart=mode=='system' or bool(shutil.which('cupsd') and shutil.which('systemd-run')),
                canScan=bool(shutil.which('scanimage')), scanner=bool(shutil.which('simple-scan')))
    if not active:
        return data
    for line in cups('lpstat', mode, '-p','-d').stdout.splitlines():
        if line.startswith('printer '):
            _, name, status = line.split(' ',2)
            data['printers'].append(dict(name=name,status=status))
        elif 'destination:' in line:
            data['default'] = line.split(':',1)[1].strip()
    data['jobs'] = cups('lpstat',mode,'-o').stdout.splitlines()
    return data


def serve():
    # This scheduler is confined to a user-only socket. No TCP or discovery.
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    SOCKET.parent.mkdir(mode=0o700, exist_ok=True)
    for name in ('cache','spool','tmp','state'):
        (ROOT/name).mkdir(mode=0o700,exist_ok=True)
    daemon = Path(shutil.which('cupsd')).resolve()
    files = ROOT/'cups-files.conf'
    config = ROOT/'cupsd.conf'
    # IPP devices advertising PDF can consume it without a conversion filter.
    (ROOT/"quickintosh.convs").write_text("application/pdf application/vnd.cups-pdf 0 -\n")
    files.write_text(f"""ServerRoot {ROOT}
ServerBin {daemon.parent.parent}/lib/cups
StateDir {ROOT}/state
CacheDir {ROOT}/cache
RequestRoot {ROOT}/spool
TempDir {ROOT}/tmp
AccessLog /dev/null
PageLog /dev/null
ErrorLog stderr
""")
    config.write_text(f"""Listen {SOCKET}
Browsing Off
DefaultShared No
WebInterface No
PreserveJobFiles No
PreserveJobHistory No
<Location />
 Order allow,deny
 Allow localhost
</Location>
<Policy default>
 <Limit All>
  Order allow,deny
  Allow localhost
 </Limit>
</Policy>
""")
    with subprocess.Popen([daemon,'-f','-c',config,'-s',files]) as proc:
        idle = time.monotonic()
        while proc.poll() is None:
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                jobs = cups('lpstat','private','-o')
                if jobs.returncode or jobs.stdout.strip():
                    idle = time.monotonic()
                elif time.monotonic()-idle >= 600:
                    proc.terminate()
                    break


def start():
    mode, active = service()
    if active:
        return
    if mode=='system':
        result = command(['systemctl','start','cups.service'], timeout=90)
    else:
        result = command(['systemd-run','--user','--collect','--unit='+UNIT,
                          '--property=RuntimeDirectory=quickintosh-cups','--property=RuntimeDirectoryMode=0700',
                          '--setenv=PATH='+os.environ['PATH'], sys.executable, __file__])
    if result.returncode == 0:
        for _ in range(40):
            if mode=='system' or SOCKET.is_socket():
                if cups('lpstat',mode,'-r').stdout.strip()=='scheduler is running':
                    return
            time.sleep(.1)
    raise RuntimeError('Could not start printing. Check service permissions and try again.')


def action(name,args,remember):
    if name=='printer-start':
        return start()
    if name=='scanner-search':
        result=command(['scanimage','-f','%v %m (%t)%n'],timeout=45)
        if result.returncode and 'no scanners' not in result.stderr.lower():
            raise RuntimeError('Scanner search failed. Check the connection and permissions.')
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
    data=info()
    mode=data['mode']
    if not data['available']:
        raise RuntimeError('The printing service is not running')
    if name=='printer-stop' and mode=='private':
        if data['jobs'] or cups('lpstat',mode,'-o').returncode:
            raise RuntimeError('Wait for print jobs to finish.')
        result=command(['systemctl','--user','stop',UNIT])
    elif name=='printer-add':
        queue=args['name'].strip()
        uri=args['uri'].strip()
        address=urlsplit(uri)
        if not re.fullmatch('[A-Za-z0-9_][A-Za-z0-9_.-]{0,62}',queue) or address.scheme not in ('ipp','ipps') or not address.hostname or address.username is not None or any(c.isspace() for c in uri):
            raise ValueError('Enter a printer name and an ipp:// or ipps:// address.')
        if any(p['name'].lower()==queue.lower() for p in data['printers']):
            raise ValueError('That printer name is already in use.')
        result=cups('lpadmin',mode,'-p',queue,'-E','-v',uri,'-m','everywhere')
    elif name=='printer-default' and args['name'] in {p['name'] for p in data['printers']}:
        if mode=='system':
            remember(Path.home()/'.cups/lpoptions')
        result=cups('lpadmin' if mode=='private' else 'lpoptions',mode,'-d',args['name'])
    elif name=='printer-pdf' and args['name'] in {p['name'] for p in data['printers']}:
        path=Path(args['file'])
        if not path.is_absolute() or not path.is_file() or path.suffix.lower()!='.pdf':
            raise ValueError('Choose a PDF document.')
        result=cups('lp',mode,'-d',args['name'],str(path))
    else:
        raise ValueError('Unknown printer.')
    if result.returncode:
        raise RuntimeError('Printing failed. Check the printer address, connection and permissions.')


if __name__=='__main__':
    serve()
