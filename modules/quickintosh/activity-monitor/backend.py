"""Linux counters. Never substitutes invented Apple-only measurements."""
import os,signal,time
import psutil
class Sampler:
 def __init__(self):
  self.previous={};self.last=time.monotonic();self.net=psutil.net_io_counters();self.disk=psutil.disk_io_counters()
 def sample(self):
  now=time.monotonic();elapsed=max(.01,now-self.last);rows=[]
  for p in psutil.process_iter(['pid','name','username','memory_info','num_threads','cpu_times','create_time','status','uids']):
   try:
    d=p.info;t=d['cpu_times'];total=t.user+t.system;key=(p.pid,d['create_time']);old=self.previous.get(key,total);self.previous[key]=total
    try:io=p.io_counters();read,write=io.read_bytes,io.write_bytes
    except (psutil.Error,PermissionError):read=write=None
    rows.append(dict(pid=p.pid,name=d['name'] or str(p.pid),user=d['username'] or '',uid=d['uids'].real,cpu=max(0,(total-old)/elapsed*100),time=total,threads=d['num_threads'],memory=d['memory_info'].rss,read=read,write=write,status=d['status'],created=d['create_time']))
   except (psutil.Error,OSError,TypeError):continue
  self.previous={ (r['pid'],r['created']):self.previous[(r['pid'],r['created'])] for r in rows}
  cpu=psutil.cpu_times_percent();mem=psutil.virtual_memory();swap=psutil.swap_memory();net=psutil.net_io_counters();disk=psutil.disk_io_counters()
  stats=dict(system=cpu.system,user=cpu.user,idle=cpu.idle,threads=sum(r['threads'] for r in rows),processes=len(rows),memory=mem._asdict(),swap=swap._asdict(),sent=(net.bytes_sent-self.net.bytes_sent)/elapsed,received=(net.bytes_recv-self.net.bytes_recv)/elapsed,read=(disk.read_bytes-self.disk.read_bytes)/elapsed if disk and self.disk else 0,write=(disk.write_bytes-self.disk.write_bytes)/elapsed if disk and self.disk else 0)
  self.last=now;self.net=net;self.disk=disk
  return rows,stats
 def terminate(self,row,force=False):
  p=psutil.Process(row['pid'])
  if p.create_time()!=row['created']:raise RuntimeError('The process has already exited.')
  if p.pid in (1,os.getpid()) or p.uids().real!=os.getuid():raise PermissionError('Only other processes owned by your user can be stopped.')
  p.send_signal(signal.SIGKILL if force else signal.SIGTERM)
