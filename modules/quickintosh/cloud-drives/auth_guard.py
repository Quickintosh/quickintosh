"""Lifetime guard for a staged authorization, not a background polling service.

A pipe closes even when Settings is killed abruptly. The guard then stops its
rclone child and removes only that private, uncommitted authorization directory.
"""
import argparse
import os
from pathlib import Path
import selectors
import shutil
import signal
import subprocess


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--watch-fd',type=int,required=True);parser.add_argument('--folder',type=Path,required=True);parser.add_argument('--socket',type=Path,required=True);parser.add_argument('command',nargs=argparse.REMAINDER);args=parser.parse_args()
    command=args.command[1:] if args.command and args.command[0]=='--' else args.command
    state=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'quickintosh/cloud/pending'
    if args.folder.parent!=state or not args.folder.name.startswith('auth-') or args.folder.is_symlink() or args.folder.stat().st_uid!=os.getuid():return 2
    read,write=os.pipe2(os.O_CLOEXEC|os.O_NONBLOCK)
    def stop(*_):
        try:os.write(write,b'x')
        except OSError:pass
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    child=None
    try:
        child=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        selector=selectors.DefaultSelector();selector.register(args.watch_fd,selectors.EVENT_READ);selector.register(read,selectors.EVENT_READ)
        pidfd=os.pidfd_open(child.pid);selector.register(pidfd,selectors.EVENT_READ)
        selector.select()  # Parent exit, explicit cancellation or rclone exit; zero idle CPU.
        os.close(pidfd);selector.close()
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=3)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
        args.socket.unlink(missing_ok=True)
        shutil.rmtree(args.folder,ignore_errors=True)
        for fd in [args.watch_fd,read,write]:
            try:os.close(fd)
            except OSError:pass
    return 0

if __name__=='__main__':raise SystemExit(main())
