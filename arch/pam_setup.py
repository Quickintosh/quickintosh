#!/usr/bin/env python3
"""Copy the host PAM policy with absolute host module paths for a Nix PAM client."""
from pathlib import Path
import os,re,sys,json,stat,tempfile

NAME=re.compile(r'^[A-Za-z0-9_.-]+$')
INCLUDE=re.compile(r'^(\s*-?(?:auth|account|password|session)\s+(?:include|substack)\s+)([\w.-]+)(\s*)$')
AT_INCLUDE=re.compile(r'^(\s*@include\s+)([\w.-]+)(\s*)$')
MODULE=re.compile(r'(?<![/\w.-])(pam_[A-Za-z0-9_-]+\.so)\b')

def source_policy(directory, name, vendor=Path('/usr/lib/pam.d')):
    local = directory/name
    return local if local.exists() else vendor/name


# Module directories of Arch, Fedora and Debian-family hosts.
MODULE_DIRS=(Path('/usr/lib/security'),Path('/usr/lib64/security'),Path('/usr/lib/x86_64-linux-gnu/security'),Path('/lib/x86_64-linux-gnu/security'))
LIBRARIES=(Path('/usr/lib/libpam.so.0'),Path('/usr/lib64/libpam.so.0'),Path('/usr/lib/x86_64-linux-gnu/libpam.so.0'),Path('/lib/x86_64-linux-gnu/libpam.so.0'))
HELPERS=(Path('/usr/bin/unix_chkpwd'),Path('/usr/sbin/unix_chkpwd'),Path('/sbin/unix_chkpwd'))

def first(paths, test=lambda p: p.exists()):
    return next((p for p in paths if test(p)), paths[0])

def host_modules():
    return first(MODULE_DIRS, lambda p: (p/'pam_unix.so').exists())

def base_policy(directory):
    """Arch and Fedora stack on system-auth; Debian, Ubuntu and Mint on common-auth."""
    for name in ('system-auth','common-auth'):
        if source_policy(directory,name).is_file():return name
    return 'system-auth'

def build_policies(directory, modules=None):
    modules=modules or host_modules()
    policies={}
    def copy(name):
        if not NAME.fullmatch(name):raise ValueError('Unsupported PAM policy name')
        target='quickintosh-'+name
        if target in policies:return target
        policies[target]='' # break include cycles while retaining PAM's own stack semantics
        rows=[]
        source=source_policy(directory, name)
        for line in source.read_text().splitlines():
            body,separator,comment=line.partition('#')
            match=INCLUDE.fullmatch(body) or AT_INCLUDE.fullmatch(body)
            if match:body=match[1]+copy(match[2])+match[3]
            def absolute(match):
                path=modules/match[1]
                return str(path)
            body=MODULE.sub(absolute,body)
            rows.append(body+(separator+comment if separator else ''))
        policies[target]='\n'.join(rows)+'\n'
        return target
    base=copy(base_policy(directory))
    policies['quickintosh-lock']='# Quickintosh Arch host policy\nauth include '+base+'\n'
    # Never submit an empty password to the host password stack in the
    # fingerprint retry loop (this can trigger pam_faillock).
    fingerprint=modules/'pam_fprintd.so'
    policies['quickintosh-lock-fprint']='# Quickintosh Arch host policy\nauth required '+str(fingerprint if fingerprint.exists() else modules/'pam_deny.so')+'\n'
    return policies

def diagnose(directory=Path('/etc/pam.d'),library=None,helper=None):
    library=library or first(LIBRARIES);helper=helper or first(HELPERS)
    checks={'host_python':Path('/usr/bin/python3').is_file(),'host_pam':library.is_file(),
            'lock_policy':(directory/'quickintosh-lock').is_file(),'host_system_auth':source_policy(directory, base_policy(directory)).is_file()}
    try:
        mode=helper.stat()
        checks['host_password_helper']=mode.st_uid==0 and bool(mode.st_mode & (stat.S_ISUID | stat.S_ISGID)) and os.access(helper,os.X_OK)
    except OSError:checks['host_password_helper']=False
    return {'checks':checks,'ready':all(checks.values()),
            'note':'No authentication attempted. Check journalctl and faillock on this Arch host if a correct password is rejected.'}

def install(directory=Path('/etc/pam.d')):
    policies=build_policies(directory)
    marker = '# Quickintosh Arch host policy\n'
    changes = {}
    for name, text in policies.items():
        target = directory/name
        data = text if text.startswith(marker) else marker + text
        if target.is_symlink():
            raise ValueError('Preserving symbolic link '+str(target))
        if target.exists():
            old = target.read_text()
            if old == data:
                continue
            # Previous versions wrote the generated includes without a header.
            if not old.startswith(marker) and old != text:
                raise ValueError('Preserving administrator policy '+str(target))
        changes[target] = data
    for target, data in changes.items():
        if target.exists():
            backup = target.with_name(target.name+'.quickintosh-backup')
            if not backup.exists():
                with open(backup, 'xb', opener=lambda path, flags: os.open(path, flags, 0o600)) as out:
                    out.write(target.read_bytes())
        with tempfile.NamedTemporaryFile(dir=directory, mode='w', delete=False) as tmp:
            tmp.write(data)
            os.fchmod(tmp.fileno(), 0o644)
        os.replace(tmp.name, target)


if __name__=='__main__':
    if sys.argv[1:]==['--doctor']:
        result=diagnose();print(json.dumps(result,indent=2));raise SystemExit(0 if result['ready'] else 1)
    if os.geteuid()!=0:raise SystemExit('Run this through sudo bash arch/system-setup.sh')
    install()
