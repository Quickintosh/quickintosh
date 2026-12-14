"""Explicit command runner, bounded output/runtime and cancellation of owned jobs."""
import codecs,json,os,selectors,signal,subprocess,sys,time,tempfile

def run(event,emit):
    command=event.get('command','')
    if not isinstance(command,str) or not command.strip() or len(command)>16384:raise ValueError('Enter a command of at most 16 KiB')
    cwd=event.get('cwd') or os.path.expanduser('~')
    if not isinstance(cwd,str) or not os.path.isabs(cwd) or not os.path.isdir(cwd):
        raise ValueError('Working directory unavailable. Start a new tab or reset to Home.')
    # Keep the directory separate from arbitrary output, including multiline paths.
    with tempfile.TemporaryFile() as directory:
        return execute(command,cwd,directory,emit)

def execute(command,cwd,directory,emit):
    fd=directory.fileno()
    script=f"trap 'builtin pwd -P >&{fd}' EXIT\n"+command
    process=subprocess.Popen(['bash','--noprofile','--norc','-c',script],cwd=cwd,
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        pass_fds=(fd,),start_new_session=True)
    def stop(*_):
        if process.poll() is None:
            try:os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError:pass
    previous=signal.signal(signal.SIGTERM,lambda *_:(stop(),sys.exit(143)))
    selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ)
    started=time.monotonic();size=0;decoder=codecs.getincrementaldecoder('utf-8')(errors='replace')
    try:
        while selector.get_map():
            if time.monotonic()-started>60:stop();emit(dict(type='output',text='\nCommand stopped after 60 seconds. Open Terminal for longer jobs.\n'));break
            for key,_ in selector.select(.1):
                chunk=os.read(key.fileobj.fileno(),8192)
                if not chunk:
                    tail=decoder.decode(b'',final=True)
                    if tail:emit(dict(type='output',text=tail))
                    selector.unregister(key.fileobj);continue
                size+=len(chunk)
                if size>256*1024:stop();emit(dict(type='output',text='\nOutput limit reached.\n'));break
                text=decoder.decode(chunk)
                if text:emit(dict(type='output',text=text))
        code=process.wait(timeout=3)
        directory.seek(0)
        path=os.fsdecode(directory.read(4097)).removesuffix('\n')
        if not os.path.isabs(path) or '\0' in path or not os.path.isdir(path):path=cwd
        emit(dict(type='exit',code=code,cwd=path))
        return code
    finally:stop();selector.close();process.stdout.close();signal.signal(signal.SIGTERM,previous)

if __name__=='__main__':
    try:
        line=sys.stdin.readline(32769)
        if len(line)>32768:raise ValueError('Command request is too large')
        run(json.loads(line),lambda event:print(json.dumps(event),flush=True))
    except (ValueError,OSError,subprocess.SubprocessError) as error:print(json.dumps(dict(type='error',text=str(error))),flush=True);sys.exit(1)
