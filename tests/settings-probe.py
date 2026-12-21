"""Exercise a QA-only IPC surface in a temporary copy, never the installed app."""
from pathlib import Path
import json, os, subprocess, sys, time

out = Path(sys.argv[1])
assert Path.home().is_relative_to('/tmp') and os.environ['WLR_BACKENDS']=='headless'
def call(*args):
    return subprocess.check_output(sys.argv[2:]+['ipc','call','settingsWindow',*args],text=True,timeout=6)
def probe():
    time.sleep(.25)
    return json.loads(call('testProbe'))
def capture(name):
    subprocess.run(['grim',str(out/(name+'.png'))],check=True)

call('navigate','general')
time.sleep(.4)
moving = json.loads(call('testHeader','true'))
assert moving == dict(glass=True, scrolling=True, fill=1, sampled=True),moving
first = probe()
resting = json.loads(call('testHeader','false'))
assert resting == dict(moving, scrolling=False),resting
for side in ('false', 'true'):
    call('testGradient', side, 'false')
    time.sleep(.3)
    ramp = json.loads(call('testGradient', side, 'true'))
    assert ramp[0] < 20 and ramp[-1] > 245, ramp
    assert abs(ramp[-1] - ramp[-2]) <= 3, ramp
    # Fine strokes should already soften in the first fifth of the fade.
    inset = 5 if side == 'true' else 10
    assert 145 < ramp[-1-inset] < 205, ramp
    assert max(abs(a-b) for a,b in zip(ramp, ramp[1:])) <= (21 if side == 'true' else 12), ramp
    assert all(a <= b+3 for a,b in zip(ramp, ramp[1:])), ramp
for light in ('true', 'false'):
    call('testFrameSetup', light, 'true', '0')
    time.sleep(.35)
    clear = json.loads(call('testFrame'))
    assert clear['native'], clear
    assert .42 <= clear['glassAlpha'] <= .46, clear
    if light == 'true':
        assert .2 <= clear['fieldAlpha'] <= .35, clear
        light_alpha = clear['glassAlpha']
    else:
        assert abs(clear['glassAlpha'] - light_alpha) <= 1 / 255, clear
    call('testFrameSetup', light, 'true', '.9')
    time.sleep(.35)
    frame = json.loads(call('testFrame'))
    assert frame['native'] and frame['alpha'] > .99, frame
    assert frame['border'] == frame['rim'] == int(light == 'true'), frame
call('testFrameSetup', 'false', 'false', '.45')
call('testSearchGlass','true')
time.sleep(.3)
visible = json.loads(call('testSearchGlass','false'))
assert visible == dict(field=True, glass=True, hover=True, overlap=True), visible
capture('search-hover')
assert json.loads(call('testSearchInput','false')) == dict(focus=True, query='h')
assert json.loads(call('testSearchInput','true')) == dict(focus=True, query='')
call('testFlags','true')
reduced = json.loads(call('testHeader','false'))
assert reduced == dict(glass=False, scrolling=False, fill=1, sampled=False),reduced
call('testFlags','false')
assert first['y'] > 0,first
call('testSearch','reduce motion')
found = probe()
assert found['page']=='general' and found['y']==first['y'],found
assert ['accessibility','Reduce Motion'] in found['results'],found
capture('search')
call('testSearch','')
assert probe()['y']==first['y']
call('testSearch','reduce motion')
call('testPick','Reduce Motion')
for _ in range(5):
    target = probe()
    if target['highlighted']: break
assert target['highlighted'],target
time.sleep(.4)
capture('destination')
assert probe()['page']=='accessibility'
call('navigate','network')
time.sleep(.6)
failed=probe()
assert failed['failed']=='network',failed
call('testRetry')
assert probe()['serial'] > failed['serial']
call('testHistory','press')
time.sleep(1.1)
capture('held')
call('testHistory','release')
call('testHistory','cancel')
assert probe()['page']=='network'
call('testHistory','key')
time.sleep(.3)
capture('key')
call('testHistory','cancel')
call('testHistory','click')
assert probe()['page']=='accessibility'
call('testJump','0')
assert probe()['page']=='general'
call('menu','forward')
assert probe()['page']=='accessibility'
call('navigate','keyboard')
assert probe()['history']==['general','accessibility','keyboard']
call('testSearch','repeat rate')
call('testPick','Key Repeat Rate')
assert probe()['history']==['general','accessibility','keyboard']
for locale,scale,light in [('pt_BR','1.25','true'),('es','1.5','false'),('en','0.85','true')]:
    call('testLayout',locale,scale,light)
    time.sleep(.7)
    capture(locale)
print('PASS search, scroll, direct route, retry, history branching and same-page selection')
call('navigate','general')
call('testFlags','true')
sizes=[]
for lang,scale,light,w,h in [('en','1','false',760,680),('pt_BR','1','true',640,480),('es','1.25','true',1000,740),('en','1.5','false',1060,760),('es','0.85','true',640,480)]:
    call('testLayout',lang,scale,light)
    time.sleep(.35)
    socket=next(Path(os.environ['XDG_RUNTIME_DIR']).glob('sway-ipc.*.sock'))
    subprocess.run(['swaymsg','-s',str(socket),f'[app_id="org.quickintosh.Settings"] resize set width {w} px height {h} px, move position center'],check=True,stdout=subprocess.DEVNULL)
    time.sleep(.4)
    size=json.loads(call('testDimensions'))
    print(size,flush=True)
    assert size['lang']==lang and abs(size['scale']-float(scale))<.01 and size['reduced']
    assert size['width']==w and size['height']==h and size['light']==(light=='true')
    capture(f'{lang}-{w}-{scale}')
    sizes.append(size)
print('PASS',len(sizes),'layout samples')
