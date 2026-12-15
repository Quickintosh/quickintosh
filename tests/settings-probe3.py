"""Test profile confirmation using a private PATH and disposable preferences."""
import json,os,subprocess,sys,time
from pathlib import Path

home=Path.home()
out=Path(sys.argv[1])
assert home.is_relative_to('/tmp') and os.environ['WLR_BACKENDS']=='headless'
assert (home/'mock/powerprofilesctl').is_file()
def call(*args):
    return subprocess.check_output(sys.argv[2:]+['ipc','call','settingsWindow',*args],text=True,timeout=8).strip()
def read(rule=''):
    if rule:call('testPower',rule)
    for _ in range(30):
        time.sleep(.1)
        state=json.loads(call('testPower',''))
        if not state['busy']:return state
    raise AssertionError(state)
def capture(name):
    time.sleep(.55)
    subprocess.run(['grim',str(out/(name+'.png'))],check=True)
assert json.loads(call('testSchedule'))==[True,True,False,True,False,False]
print('PASS Night Shift boundaries, overnight, daytime and equal times',flush=True)
call('navigate','battery')
capture('energy')
initial=read()
print(initial,flush=True)
assert initial['profile']=='balanced' and initial['available'] and initial['watching'] and not initial['owner']
assert call('testBattery','true')=='Battery'
capture('battery')
assert call('testBattery','false')=='Energy'
saved=read('always')
assert saved['rule']=='always' and saved['profile']=='power-saver' and not saved['error'],saved
for mode in ['ignore','refuse']:
    flag=home/mode
    flag.touch()
    state=read('never')
    assert state['error'] and state['profile']=='power-saver' and state['rule']=='always',state
    flag.unlink()
capture('failure')
state=read('never')
assert not state['error'] and state['rule']=='never' and state['profile']=='balanced',state
call('navigate','general')
time.sleep(.55)
assert not read()['watching']
data=json.loads((home/'.config/quickintosh/shell-config.json').read_text())
assert data['battery']['lowPowerRule']=='never',data.get('battery')
print('PASS desktop/notebook, confirmed write, mismatched read, refusal, recovery, saved rule and observer cleanup')
