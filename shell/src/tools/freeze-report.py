"""Watch the desktop while someone makes it freeze, and say what it waited for.

    freeze-report.py [seconds]

Nothing is changed and nothing leaves this computer. The report names programs, never the titles of
their windows. It needs only Python, so it can also be run by itself.
"""
import glob,json,os,shutil,socket,subprocess,sys,threading,time

STEP=.1 # Seconds between two questions to the compositor.
SLOW=.15 # An answer that takes longer was a freeze that can be seen.
AFTER=3 # What happens this long after a switch belongs to it.
STUCK=.5 # The shell draws and answers on one thread. Busy for longer without a pause, it shows as frozen.

def read(path):
    try:
        with open(path) as file:return file.read()
    except OSError:return ''

def pressure(text):
    """Microseconds in which some, and all, of the programs waited."""
    result={'some':0,'full':0}
    for line in text.splitlines():
        kind,*fields=line.split()
        for field in fields:
            if field.startswith('total='):result[kind]=int(field[6:])
    return result

def numbers(text):return {line.split()[0].rstrip(':'):int(line.split()[1]) for line in text.splitlines() if len(line.split())>1}

def process(pid):
    """(name, major faults, processor seconds) of a process."""
    text=read(f'/proc/{pid}/stat')
    if not text:return None
    name=text[text.index('(')+1:text.rindex(')')];fields=text[text.rindex(')')+2:].split()
    return name,int(fields[9]),(int(fields[11])+int(fields[12]))/os.sysconf('SC_CLK_TCK')

def sample():
    page=os.sysconf('SC_PAGE_SIZE');vm=numbers(read('/proc/vmstat'));memory=numbers(read('/proc/meminfo'))
    row={'time':time.monotonic(),'swapin':vm.get('pswpin',0)*page,'swapout':vm.get('pswpout',0)*page,
         'reread':vm.get('workingset_refault_file',0)*page,
         'available':memory.get('MemAvailable',0)*1024,'total':memory.get('MemTotal',0)*1024,
         'swapused':(memory.get('SwapTotal',0)-memory.get('SwapFree',0))*1024}
    for name in ('cpu','memory','io'):
        for kind,value in pressure(read('/proc/pressure/'+name)).items():row[f'{name}_{kind}']=value
    return row

class Compositor:
    def __init__(self):
        runtime=os.environ.get('XDG_RUNTIME_DIR','/run/user/%d'%os.getuid());signature=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')
        folders=[f'{runtime}/hypr/{signature}'] if signature else sorted(glob.glob(runtime+'/hypr/*'),key=os.path.getmtime,reverse=True)
        self.folder=next((f for f in folders if os.path.exists(f+'/.socket.sock')),None)
        if not self.folder:raise SystemExit('Run this inside the desktop session: no running compositor was found.')
        self.pid=int((read(self.folder+'/hyprland.lock').split() or ['0'])[0])
    def ask(self,question,limit=20):
        with socket.socket(socket.AF_UNIX) as link:
            link.settimeout(limit);link.connect(self.folder+'/.socket.sock');link.sendall(question.encode());answer=b''
            while part:=link.recv(65536):answer+=part
            return answer.decode(errors='replace')
    def events(self,seen,stop):
        """Record when which program got the focus."""
        with socket.socket(socket.AF_UNIX) as link:
            link.connect(self.folder+'/.socket2.sock');link.settimeout(.5);buffer=b''
            while not stop.is_set():
                try:part=link.recv(65536)
                except socket.timeout:continue
                if not part:return
                *lines,buffer=(buffer+part).split(b'\n')
                for line in lines:
                    name,_,data=line.decode(errors='replace').partition('>>')
                    if name=='activewindow' and data.split(',')[0]:seen.append((time.monotonic(),data.split(',')[0]))

class Shell:
    """Whether the main thread of each part of the shell comes back for new work. The desktop can move on while the
    Dock, the menu bar and the notifications stand still, which no question to the compositor shows."""
    def __init__(self):self.last={};self.rows={}
    @staticmethod
    def find():
        for folder in glob.glob('/proc/[0-9]*'):
            try:
                if os.stat(folder).st_uid==os.getuid() and 'quickshell' in os.path.basename(os.readlink(folder+'/exe')):yield int(folder[6:])
            except OSError:continue # It ended, or belongs to someone else.
    def sample(self,pids,at):
        for pid in pids:
            text=read(f'/proc/{pid}/task/{pid}/stat')
            if not text:continue
            fields=text[text.rindex(')')+2:].split();turns=read(f'/proc/{pid}/task/{pid}/schedstat').split()
            # Time on a processor, and time ready for one while others had it.
            used,queued=(int(x)/1e9 for x in turns[:2]) if len(turns)==3 else ((int(fields[11])+int(fields[12]))/os.sysconf('SC_CLK_TCK'),0)
            before=self.last.get(pid);self.last[pid]=(at,used,queued)
            if not before:continue
            place=read(f'/proc/{pid}/task/{pid}/wchan');kind='';used-=before[1];queued-=before[2]
            if used+queued>=.75*(at-before[0]):kind='busy' if used>=queued else 'queued'
            # Time in the queue is only counted once it gets its turn.
            elif fields[0]=='R' and used<.1*(at-before[0]):kind='queued'
            elif fields[0]=='D' or fields[0]=='S' and place not in ('','0') and 'poll' not in place:kind='waiting'
            self.rows.setdefault(pid,[]).append((before[0],at,kind))
    def stalls(self):
        """(start, end, share of the time that it computed), the longest first."""
        found=[]
        for rows in self.rows.values():
            run=[]
            for row in rows+[(0,0,'')]:
                if row[2]:run.append(row);continue
                if run and run[-1][1]-run[0][0]>=STUCK:
                    found.append((run[0][0],run[-1][1],sum(end-begin for begin,end,kind in run if kind=='busy')/sum(end-begin for begin,end,_ in run)))
                run=[]
        return sorted(found,key=lambda stall:stall[0]-stall[1])

class Video:
    """Video memory in use, as (time, used, total) in bytes. A graphics card that sleeps is left asleep."""
    def __init__(self):
        self.rows=[];self.child=None;self.cards=[]
        tool=shutil.which('nvidia-smi',path=os.environ.get('PATH','')+':/usr/bin:/run/current-system/sw/bin')
        for card in glob.glob('/sys/class/drm/card[0-9]/device'):
            if read(card+'/power/runtime_status').strip()=='suspended':continue
            if os.path.exists(card+'/mem_info_vram_total'):self.cards.append(card)
            elif read(card+'/vendor').strip()=='0x10de' and not self.child and tool:
                self.child=subprocess.Popen([tool,'--query-gpu=memory.used,memory.total','--format=csv,noheader,nounits','--loop-ms=500'],
                                            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
                threading.Thread(target=self.follow,daemon=True).start()
    def follow(self):
        for line in self.child.stdout:
            try:used,total=(int(x)*1048576 for x in line.split(','))
            except ValueError:continue
            self.rows.append((time.monotonic(),used,total))
    def sample(self):
        for card in self.cards:
            try:self.rows.append((time.monotonic(),int(read(card+'/mem_info_vram_used')),int(read(card+'/mem_info_vram_total'))))
            except ValueError:pass
    def share(self,start,end):
        """The fullest that it was."""
        return max((used/total for at,used,total in self.rows if start-1<=at<=end+1 and total),default=None)
    def close(self):
        if self.child:self.child.terminate();self.child.wait()

def between(rows,start,end):
    """What changed from the last sample before start to the first after end."""
    first=next((r for r in reversed(rows) if r['time']<=start),rows[0]);last=next((r for r in rows if r['time']>=end),rows[-1])
    span=max(last['time']-first['time'],.001);result={'span':span,'available':min(r['available'] for r in rows if first['time']<=r['time']<=last['time'])}
    for key in first:
        if key in ('time','available','total','swapused'):continue
        change=last[key]-first[key]
        result[key]=change/1e6/span if key.rsplit('_',1)[-1] in ('some','full') else change
    return result

def cause(change,video):
    """What a freeze waited for, the likeliest first. Shares are of the time that it lasted."""
    found=[]
    if change['swapin']>8*1048576 and change['memory_some']>.1:
        found.append(f"memory: {change['swapin']/1048576:.0f} MB had to come back from swap; programs waited for memory {change['memory_some']:.0%} of the time")
    elif change['memory_full']>.1:
        found.append(f"memory: every program waited for it {change['memory_full']:.0%} of the time, without swap")
    if video is not None and video>.92:found.append(f'video memory: {video:.0%} full, so the driver moves pictures of windows in and out')
    if change['io_full']>.2 and not found:found.append(f"disk: every program waited for it {change['io_full']:.0%} of the time")
    if change['cpu_some']>.5:found.append(f"processor: programs waited for a turn {change['cpu_some']:.0%} of the time")
    return found or ['none of memory, video memory, disk and processor: the compositor or the graphics driver itself']

def report(rows,answers,switches,video,compositor,stalls=()):
    lines=[];start=rows[0]['time'];freezes=[]
    for at,took in answers:
        if took<SLOW:continue
        if freezes and at-freezes[-1][1]<.3:freezes[-1][1]=at+took
        else:freezes.append([at,at+took])
    total=rows[0]['total'];lines.append(f"Memory {total/2**30:.1f} GB, least free {min(r['available'] for r in rows)/2**30:.1f} GB, swap in use {rows[-1]['swapused']/2**30:.1f} GB")
    whole=video.share(start,rows[-1]['time']);lines.append('Video memory: '+('not measured' if whole is None else f'{whole:.0%} at most'))
    if compositor[0] and compositor[1]:
        lines.append(f"Compositor: {compositor[1][1]-compositor[0][1]} reads from disk or swap, processor {(compositor[1][2]-compositor[0][2])/(rows[-1]['time']-start):.0%}")
    if not os.path.exists('/proc/pressure/memory'):lines.append('This kernel does not report pressure (psi=1), so causes are less certain.')
    lines.append('');lines.append(f'Freezes of the whole desktop: {len(freezes)}')
    for begin,end in freezes:
        lines.append(f'  after {begin-start:.1f} s, for {end-begin:.2f} s');lines.extend('    '+text for text in cause(between(rows,begin,end),video.share(begin,end)))
    lines.append('');lines.append(f'Dock, menu bar and notifications stuck: {len(stalls)}')
    for begin,end,busy in stalls[:12]:
        lines.append(f'  after {begin-start:.1f} s, for {end-begin:.1f} s: '+('the shell computed all the time, a fault of the shell' if busy>.5 else 'the shell waited for the processor, the graphics driver, the disk or another program'))
        if busy<=.5:lines.extend('    '+text for text in cause(between(rows,begin,end),video.share(begin,end)))
    if len(stalls)>12:lines.append(f'  and {len(stalls)-12} shorter ones')
    lines.append('');lines.append(f'Switches to another program: {len(switches)}')
    for index,(at,name) in enumerate(switches):
        end=min(at+AFTER,switches[index+1][0] if index+1<len(switches) else at+AFTER);change=between(rows,at,max(end,at+STEP));share=video.share(at,end)
        lines.append(f"  after {at-start:.1f} s, {name}: {change['swapin']/1048576:.0f} MB from swap, waited for memory {change['memory_some']:.0%}, disk {change['io_some']:.0%}, processor {change['cpu_some']:.0%}"
                     +('' if share is None else f', video memory {share:.0%}'))
    return '\n'.join(lines)

def main(seconds):
    compositor=Compositor();video=Video();shell=Shell();rows=[sample()];answers=[];switches=[];stop=threading.Event();before=process(compositor.pid)
    def watch():
        # Apart from the questions: a compositor that does not answer must not stop the samples.
        pids=list(shell.find());looked=time.monotonic()
        while not stop.wait(.1):
            rows.append(sample());video.sample();at=time.monotonic()
            if at-looked>2:pids=list(shell.find());looked=at
            shell.sample(pids,at)
    threads=[threading.Thread(target=watch),threading.Thread(target=compositor.events,args=(switches,stop))]
    for thread in threads:thread.start()
    print(f'Watching for {seconds:.0f} seconds. Switch to the heavy applications now, until it freezes.',flush=True)
    end=time.monotonic()+seconds
    try:
        while time.monotonic()<end:
            at=time.monotonic()
            try:compositor.ask('/version')
            except socket.timeout:pass
            answers.append((at,time.monotonic()-at));time.sleep(STEP)
    except KeyboardInterrupt:pass
    finally:
        stop.set()
        for thread in threads:thread.join()
        video.close()
    rows.append(sample());print('\n'+report(rows,answers,switches,video,(before,process(compositor.pid)),shell.stalls()))

if __name__=='__main__':
    try:length=float(sys.argv[1]) if len(sys.argv)>1 else 60
    except ValueError:raise SystemExit(__doc__)
    main(max(1,min(600,length)))
