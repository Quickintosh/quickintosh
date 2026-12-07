"""One low-battery event per device/episode; independent of GI and desktop IO."""
import hashlib
import math

LEVELS=(50,40,30,25,20,15,10,5)


def settings(values):
    """Only explicitly enabled monitoring, bounded levels and device switches."""
    result={}
    if 'batteryAlerts' in values:result['batteryAlerts']=values['batteryAlerts'] is True
    if 'batteryAlertLevel' in values:
        level=values['batteryAlertLevel']
        if type(level) is not int or level not in LEVELS:raise ValueError('Choose a battery alert level')
        result['batteryAlertLevel']=level
    if 'batteryAlertDevices' in values:
        devices=values['batteryAlertDevices']
        if not isinstance(devices,dict) or len(devices)>80:raise ValueError('Invalid battery device switches')
        if any(not isinstance(key,str) or not key or len(key)>256 or type(value) is not bool for key,value in devices.items()):raise ValueError('Invalid battery device switch')
        result['batteryAlertDevices']=devices.copy()
    return result


def step(previous,devices,preferences):
    preferences=preferences if isinstance(preferences,dict) else {}
    enabled=preferences.get('batteryAlerts') is True
    level=preferences.get('batteryAlertLevel',15)
    if type(level) is not int or level not in LEVELS:level=15
    switches=preferences.get('batteryAlertDevices',{})
    if not isinstance(switches,dict):switches={}
    previous=previous if isinstance(previous,dict) else {}
    state={};events=[]
    for device in devices[:40]:
        if not isinstance(device,dict):continue
        identifier=device.get('id')
        if not isinstance(identifier,str) or not identifier:continue
        old=previous.get(identifier,{})
        old=old if isinstance(old,dict) else {}
        latched=bool(old.get('latched'))
        selected=switches.get(identifier,device.get('kind')!='laptop') is True
        if not enabled or not selected:latched=False
        value=device.get('percent')
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=100:
            state[identifier]={'latched':latched};continue
        if device.get('connected') is False:
            state[identifier]={'latched':latched};continue
        # A small recovery band avoids repeated alerts around the chosen level.
        if value>=level+5:latched=False
        if enabled and selected and value<level and not latched and not device.get('charging'):
            latched=True
            events.append(dict(id='battery-alert-'+hashlib.sha256(identifier.encode()).hexdigest()[:20],device=identifier,name=str(device.get('name') or 'Device')[:120],percent=round(value),threshold=level))
        state[identifier]={'latched':latched}
    return state,events
