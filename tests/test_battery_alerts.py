from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from battery_alerts import step,settings

class BatteryAlerts(unittest.TestCase):
 def device(self,percent=10,**values):return dict(id='headset',name='Headset',kind='headphones',percent=percent,connected=True,charging=False,**values)
 def test_opt_in_and_no_duplicate_computer_alert_by_default(self):
  self.assertFalse(step({},[self.device()],{})[1])
  laptop=dict(self.device(),id='laptop',kind='laptop')
  self.assertFalse(step({},[laptop],{'batteryAlerts':True})[1])
  self.assertEqual(len(step({},[laptop],{'batteryAlerts':True,'batteryAlertDevices':{'laptop':True}})[1]),1)
 def test_one_event_until_recovery_and_json_roundtrip(self):
  state,events=step({},[self.device()],{'batteryAlerts':True});self.assertEqual(events[0]['percent'],10)
  state=json.loads(json.dumps(state));self.assertFalse(step(state,[self.device(8)],{'batteryAlerts':True})[1])
  state,_=step(state,[self.device(19)],{'batteryAlerts':True});self.assertFalse(step(state,[self.device(14)],{'batteryAlerts':True})[1])
  state,_=step(state,[self.device(20)],{'batteryAlerts':True});self.assertEqual(len(step(state,[self.device(14)],{'batteryAlerts':True})[1]),1)
 def test_below_not_equal_and_device_switch(self):
  self.assertFalse(step({},[self.device(15)],{'batteryAlerts':True})[1])
  self.assertFalse(step({},[self.device()],{'batteryAlerts':True,'batteryAlertDevices':{'headset':False}})[1])
  self.assertEqual(len(step({},[self.device(24)],{'batteryAlerts':True,'batteryAlertLevel':25})[1]),1)
 def test_charging_disconnected_or_invalid_readings_never_alert(self):
  for values in [{'charging':True},{'connected':False},{'percent':float('nan')},{'percent':-1},{'percent':101},{'percent':'10'},{'percent':True}]:
   self.assertFalse(step({},[dict(self.device(),**values)],{'batteryAlerts':True})[1])
 def test_disconnect_or_charging_does_not_rearm_low_episode(self):
  state,_=step({},[self.device()],{'batteryAlerts':True})
  for values in [{'connected':False},{'charging':True}]:
   state,_=step(state,[dict(self.device(),**values)],{'batteryAlerts':True});self.assertFalse(step(state,[self.device()],{'batteryAlerts':True})[1])
 def test_multiple_devices_are_independent_and_ids_stable(self):
  _,events=step({},[self.device(),dict(self.device(),id='mouse',name='Mouse')],{'batteryAlerts':True});self.assertEqual(len(events),2);self.assertNotEqual(events[0]['id'],events[1]['id'])
  self.assertEqual(events[0]['id'],step({},[self.device()],{'batteryAlerts':True})[1][0]['id'])
 def test_preferences_reject_unsupported_values(self):
  for value in [dict(batteryAlertLevel=True),dict(batteryAlertLevel=99),dict(batteryAlertDevices=[]),dict(batteryAlertDevices={'headset':'true'})]:
   with self.assertRaises(ValueError):settings(value)
  self.assertEqual(settings(dict(batteryAlertLevel=20,batteryAlertDevices={'headset':False},other='ignored')),dict(batteryAlertLevel=20,batteryAlertDevices={'headset':False}))
 def test_bounded_inventory_and_absent_devices_expire(self):
  state,events=step({'gone':{'latched':True}},[dict(self.device(),id=str(i)) for i in range(80)],{'batteryAlerts':True});self.assertEqual(len(state),40);self.assertEqual(len(events),40);self.assertNotIn('gone',state)
if __name__=='__main__':unittest.main()
