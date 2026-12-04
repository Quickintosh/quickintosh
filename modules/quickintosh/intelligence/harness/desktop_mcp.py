"""Task-scoped desktop MCP. Only enabled capabilities on a visible assistant.
No background capture: each observation is bounded and requested by the agent.
"""
import base64,json,math,os,subprocess,sys,time,wave,io
from pathlib import Path
STATE=Path(os.environ['QUICKINTOSH_INTELLIGENCE_STATE']);RUNTIME=Path(os.environ['QUICKINTOSH_INTELLIGENCE_RUNTIME']);TOKEN=os.environ.get('QUICKINTOSH_DESKTOP_TASK','');last_screen=0.0
def checked(name):
    config=json.loads((STATE/'features.json').read_text());grant=json.loads((RUNTIME/'desktop-grant.json').read_text());popup=json.loads((RUNTIME/'popup-state.json').read_text())
    if not TOKEN or grant.get('token')!=TOKEN or grant.get('expires',0)!=0 and grant.get('expires',0)<time.time() or not popup.get('visible') and not config.get('backgroundDesktop',False):raise PermissionError('Desktop access is not active for this visible task')
    try:
        owner=int(grant['ownerPid'])
        if owner<2:raise ValueError()
        os.kill(owner,0)
    except (KeyError,ValueError,ProcessLookupError):raise PermissionError('The task owner is no longer running')
    if not config.get('backgroundDesktop',False):
        try:os.kill(int(popup['pid']),0)
        except (KeyError,ValueError,ProcessLookupError):raise PermissionError('The assistant is no longer running')
    if not config.get(name,False):raise PermissionError('Enable this capability in Inteligence Settings')
    return config

def run(args,input=None,timeout=5):return subprocess.run(args,input=input,capture_output=True,check=True,timeout=timeout).stdout

def number(value,low,high):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:raise ValueError('Invalid coordinate or duration')
    return int(value)

def pointer(x,y):
    x=number(x,-32768,32768);y=number(y,-32768,32768)
    run(['hyprctl','eval',f'hl.dispatch(hl.dsp.cursor.move({{x={x},y={y}}}))'])

def input_events(value):run([os.environ.get('QUICKINTOSH_DOTOOL','dotool')],value.encode(),timeout=10)

def call(name,args):
    if name=='screen':
        global last_screen
        cfg=checked('screen')
        if time.monotonic()-last_screen<1/max(.2,min(5,cfg.get('screenFps',1))):raise ValueError('Screen update rate reached; wait before observing again')
        last_screen=time.monotonic();monitors=json.loads(run(['hyprctl','-j','monitors']));width=max(m['x']+m['width']/m['scale'] for m in monitors)-min(m['x'] for m in monitors);scale=min(1,cfg.get('screenWidth',1280)/max(1,width),max(.1,float(args.get('scale',1))))
        image=run(['grim','-t','jpeg','-q','85','-s',str(scale),'-'],timeout=8)
        checked('screen')
        if len(image)>8*1024*1024:raise ValueError('Screen image is too large; request a smaller scale')
        return [{'type':'text','text':json.dumps({'captureScale':scale,'originX':min(m['x'] for m in monitors),'originY':min(m['y'] for m in monitors),'coordinateRule':'Global logical coordinate = image pixel / captureScale + origin. Use screen_info for monitor geometry.'})},{'type':'image','mimeType':'image/jpeg','data':base64.b64encode(image).decode()}]
    if name=='screen_info':
        checked('screen');monitors=json.loads(run(['hyprctl','-j','monitors']));return [{'type':'text','text':json.dumps([{'name':m['name'],'x':m['x'],'y':m['y'],'width':m['width'],'height':m['height'],'scale':m['scale']} for m in monitors])}]
    if name=='system_audio':
        cfg=checked('systemAudio');seconds=number(args.get('seconds',5),1,min(30,cfg.get('audioSeconds',8)))
        sink=run(['pactl','get-default-sink']).decode().strip()
        proc=subprocess.Popen(['parec','--device='+sink+'.monitor','--format=s16le','--latency-msec=50','--process-time-msec=25','--rate=16000','--channels=1'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+seconds;data=b''
        try:
            while time.monotonic()<deadline:
                checked('systemAudio')
                try:data,_=proc.communicate(timeout=min(.2,max(.01,deadline-time.monotonic())));break
                except subprocess.TimeoutExpired:pass
            checked('systemAudio')
        finally:
            proc.terminate()
            try:data,_=proc.communicate(timeout=2)
            except subprocess.TimeoutExpired:proc.kill();data,_=proc.communicate()
        data=data[:32000*seconds]
        output=io.BytesIO()
        with wave.open(output,'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(data)
        return [{'type':'audio','mimeType':'audio/wav','data':base64.b64encode(output.getvalue()).decode()}]
    checked('control')
    if name=='click':
        pointer(args['x'],args['y']);button={'left':'BTN_LEFT','right':'BTN_RIGHT','middle':'BTN_MIDDLE'}.get(args.get('button','left'))
        if not button:raise ValueError('Invalid pointer button')
        count=number(args.get('count',1),1,2);input_events(('buttondown '+button+'\nbuttonup '+button+'\n')*count)
    elif name=='drag':
        pointer(args['x1'],args['y1']);drag=subprocess.Popen([os.environ.get('QUICKINTOSH_DOTOOL','dotool')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);drag.stdin.write(b'buttondown BTN_LEFT\n');drag.stdin.flush()
        try:
            steps=20;duration=max(.15,min(2,float(args.get('duration',.4))))
            for i in range(1,steps+1):checked('control');pointer(args['x1']+(args['x2']-args['x1'])*i/steps,args['y1']+(args['y2']-args['y1'])*i/steps);time.sleep(duration/steps)
        finally:
            try:drag.stdin.write(b'buttonup BTN_LEFT\n');drag.stdin.close();drag.wait(timeout=2)
            except (OSError,subprocess.TimeoutExpired):drag.kill();drag.wait()
    elif name=='type':
        text=args.get('text','')
        if not isinstance(text,str) or len(text)>20000 or '\0' in text:raise ValueError('Invalid input text')
        lines=text.replace('\r\n','\n').replace('\r','\n').split('\n');input_events('\nkey Return\n'.join('type '+line for line in lines)+'\n')
    elif name=='key':
        chord=args.get('chord','')
        if not isinstance(chord,str) or len(chord)>100 or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_+-' for c in chord):raise ValueError('Invalid keyboard chord')
        input_events('key '+chord+'\n')
    elif name=='scroll':input_events('wheel '+str(number(args.get('amount',1),-30,30))+'\n')
    else:raise ValueError('Unknown desktop tool')
    return [{'type':'text','text':'Action completed'}]

TOOLS=[('screen','Capture the current screen. Coordinates use screen_info global logical pixels.',{'scale':{'type':'number'}}),('screen_info','Read monitor geometry and scale.',{}),('click','Click a global logical coordinate.',{'x':{'type':'number'},'y':{'type':'number'},'button':{'type':'string'},'count':{'type':'integer'}}),('drag','Drag between global logical coordinates.',{k:{'type':'number'} for k in ['x1','y1','x2','y2','duration']}),('type','Type literal text into the focused application.',{'text':{'type':'string'}}),('key','Press a keyboard chord, for example ctrl+c.',{'chord':{'type':'string'}}),('scroll','Scroll the pointer location.',{'amount':{'type':'integer'}}),('system_audio','Capture a bounded sample of the system output; requires system-audio permission.',{'seconds':{'type':'integer'}})]
def main():
    for line in sys.stdin:
        try:
            request=json.loads(line);method=request.get('method');ident=request.get('id')
            if ident is None:continue
            if method=='initialize':result={'protocolVersion':'2024-11-05','capabilities':{'tools':{}},'serverInfo':{'name':'quickintosh-desktop','version':'1.0'}}
            elif method=='tools/list':result={'tools':[{'name':name,'description':description,'inputSchema':{'type':'object','properties':props,'additionalProperties':False}} for name,description,props in TOOLS]}
            elif method=='tools/call':
                try:result={'content':call(request['params']['name'],request['params'].get('arguments',{}))}
                except Exception as error:result={'isError':True,'content':[{'type':'text','text':str(error)[:300]}]}
            elif method=='ping':result={}
            else:raise ValueError('Unsupported MCP method')
            print(json.dumps({'jsonrpc':'2.0','id':ident,'result':result}),flush=True)
        except Exception:
            if 'ident' in locals() and ident is not None:print(json.dumps({'jsonrpc':'2.0','id':ident,'error':{'code':-32602,'message':'Invalid request'}}),flush=True)
if __name__=='__main__':main()
