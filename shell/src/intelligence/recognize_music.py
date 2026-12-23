"""One explicit, bounded system-output sample; no background microphone access."""
import asyncio,fcntl,json,os,subprocess,sys,tempfile,wave
from pathlib import Path
from urllib.parse import urlparse,quote

def track_result(response):
 track=response.get('track') if isinstance(response,dict) else getattr(response,'track',None)
 def field(name):return track.get(name) if isinstance(track,dict) else getattr(track,name,None)
 if not track or not field('title'):return None
 title=str(field('title'))[:300];artist=str(field('subtitle') or '')[:300];url=field('shazam_url') or field('url') or ''
 parsed=urlparse(url)
 if parsed.scheme!='https' or not (parsed.hostname=='shazam.com' or (parsed.hostname or '').endswith('.shazam.com')):url='https://www.shazam.com/search/'+quote(title+' '+artist,safe='')
 return {'title':title,'artist':artist,'url':url}

async def recognize(path):
 from shazamio import Shazam
 shazam=Shazam()
 try:return track_result(await asyncio.wait_for(shazam.recognize(str(path)),25))
 finally:
  close=getattr(shazam,'close',None)
  if close:await close()

def capture(path,seconds=4):
 if seconds not in (4,8,12):raise ValueError("Unsupported sample duration")
 size=seconds*32000
 sink=subprocess.check_output(['pactl','get-default-sink'],text=True,timeout=3).strip()
 if not sink or '\n' in sink:raise RuntimeError('Audio output unavailable')
 # A short first sample; an additional longer sample is used only on no match.
 process=subprocess.Popen(['parec','--device='+sink+'.monitor','--format=s16le','--rate=16000','--channels=1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 try:
  import selectors,time
  data=bytearray();deadline=time.monotonic()+seconds+3
  with selectors.DefaultSelector() as poll:
   poll.register(process.stdout,selectors.EVENT_READ)
   while len(data)<size:
    if time.monotonic()>deadline:raise TimeoutError('Audio capture timed out')
    if poll.select(.2):
     chunk=os.read(process.stdout.fileno(),min(32768,size-len(data)))
     if not chunk:raise RuntimeError('Audio output unavailable')
     data.extend(chunk)
  with wave.open(str(path),'wb') as audio:audio.setnchannels(1);audio.setsampwidth(2);audio.setframerate(16000);audio.writeframes(data)
 finally:
  process.terminate()
  try:process.wait(timeout=2)
  except subprocess.TimeoutExpired:process.kill();process.wait()
  process.stdout.close()

async def recognize_progressively(path):
 for seconds in (4,8):
  await asyncio.to_thread(capture,path,seconds)
  track=await recognize(path)
  if track:return track
 return None

def prepare_assistant():
 try:
  account=json.loads(subprocess.check_output(['quickintosh-intelligence','web-status'],text=True,timeout=10))
  if account.get('status')!='authenticated':return False
  subprocess.run(['quickintosh-intelligence','music','--stdin'],input=json.dumps({'pending':True,'title':''}),text=True,timeout=5,check=True)
  return True
 except (OSError,ValueError,subprocess.SubprocessError):return False

async def recognize_with_assistant(path):
 # Warm voice only for this explicit shortcut, concurrently with audio capture.
 preparation=asyncio.create_task(asyncio.to_thread(prepare_assistant))
 track=await recognize_progressively(path)
 return track,await preparation

def notify(text):subprocess.run(['notify-send','-a','Quickintosh','-i','audio-x-generic','Quickintosh',text],timeout=3,check=False)
def main():
 from control import RUNTIME

 RUNTIME.mkdir(parents=True,exist_ok=True,mode=0o700)
 with (RUNTIME/'music-recognition.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return
  lang=os.environ.get('LANG','en')[:2]
  notify({'pt':'Ouvindo o áudio do computador…','es':'Escuchando el audio del equipo…'}.get(lang,'Listening to computer audio…'))
  try:
   with tempfile.TemporaryDirectory(prefix='music-',dir=RUNTIME) as folder:
    path=Path(folder)/'sample.wav';track,assistant=asyncio.run(recognize_with_assistant(path))
   if not track:notify({'pt':'Não consegui identificar a música. Tente outro trecho.','es':'No pude identificar la canción. Prueba otro fragmento.'}.get(lang,'No song identified. Try another segment.'));return
   if assistant:subprocess.run(['quickintosh-intelligence','music','--stdin'],input=json.dumps(track),text=True,timeout=10,check=True)
   else:subprocess.Popen(['xdg-open',track['url']],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
  except Exception:notify({'pt':'Não foi possível reconhecer a música. Verifique o áudio e a conexão.','es':'No se pudo reconocer la canción. Revisa el audio y la conexión.'}.get(lang,'Unable to identify the song. Check audio and connection.'))
if __name__=='__main__':main()
