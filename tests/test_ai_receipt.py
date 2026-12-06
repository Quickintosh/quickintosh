"""Local price inputs and one-shot scheduled receipt contracts; no user logs."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).parents[1]/'modules/quickintosh/island-shelf'
spec=importlib.util.spec_from_file_location('dashboard_receipt',ROOT/'dashboard_tools.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Clock(datetime):
 @classmethod
 def now(cls,tz=None):return datetime(2026,12,6,12,30,tzinfo=timezone.utc)
class ReceiptTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.client=mod.DashboardTools(self.temp.name)
  self.client.secret=lambda *a,**k:self.fail('Local receipts must not use the keyring')
 def configure(self,**values):return self.client.handle(dict(tool='aiStats',action='configure',**values))
 def receipt(self):return {'receipt':{'inputTokens':1000000,'outputTokens':500000,'activeSeconds':3660},'rows':[],'note':'Local data only.'}
 def test_optional_costs_are_explicit_user_rate_estimates(self):
  self.configure(inputRate='2',outputRate='4',monthlyPlan='20',currency='usd',refreshSeconds=21600)
  with patch('runpy.run_path',return_value={'scan':lambda **kwargs:self.receipt()}):result=self.client.handle({'tool':'aiStats'})
  self.assertEqual(result['rows'][0]['value'],'USD 4.00');self.assertEqual(result['rows'][1]['value'],'USD 20.00');self.assertEqual(result['refreshSeconds'],21600);self.assertIn('not reconstructed',result['note'])
 def test_blank_rates_do_not_invent_provider_prices(self):
  self.configure()
  with patch('runpy.run_path',return_value={'scan':lambda **kwargs:self.receipt()}):result=self.client.handle({'tool':'aiStats'})
  self.assertEqual(result['rows'],[])
 def test_validation_rejects_bad_rates_time_and_credentials(self):
  for value in [{'inputRate':'NaN'},{'outputRate':'-1'},{'monthlyPlan':'Infinity'},{'receiptTime':'24:00'},{'receiptTime':'1:5'},{'refreshSeconds':60},{'currency':'../USD'},{'credential':'unexpected-secret'}]:
   with self.subTest(value=value),self.assertRaises(ValueError):self.configure(**value)
 def test_daily_receipt_is_once_across_worker_restarts(self):
  self.configure(notifyReceipt=True,receiptTime='00:00');self.client.ai_stats=lambda event:self.receipt()
  with patch.object(mod,'datetime',Clock):
   result=self.client.handle({'tool':'aiStats','action':'dueReceipt'});self.assertTrue(result['receiptReady']);self.assertEqual(result['activity']['kind'],'aiStats');self.assertEqual(result['activity']['value'],'1h 01m')
   other=mod.DashboardTools(self.temp.name);other.ai_stats=lambda event:self.fail('Already delivered must not rescan')
   self.assertEqual(other.handle({'tool':'aiStats','action':'dueReceipt'}),{'receiptReady':False})
 def test_before_time_and_disabled_do_not_scan(self):
  self.configure(notifyReceipt=True,receiptTime='23:59');self.client.ai_stats=lambda event:self.fail('Not due must not scan')
  with patch.object(mod,'datetime',Clock):self.assertFalse(self.client.due_receipt()['receiptReady'])
  self.configure(notifyReceipt=False,receiptTime='00:00')
  self.assertFalse(self.client.due_receipt()['receiptReady'])
 def test_schedule_change_during_scan_cancels_old_due_card(self):
  self.configure(notifyReceipt=True,receiptTime='00:00')
  def scan(event):self.configure(notifyReceipt=True,receiptTime='23:59');return self.receipt()
  self.client.ai_stats=scan
  with patch.object(mod,'datetime',Clock):self.assertFalse(self.client.due_receipt()['receiptReady'])
  self.assertNotIn('aiReceiptDay',self.client.load())
 def test_config_save_preserves_concurrent_monitor_state(self):
  def secret(*args,**kwargs):self.client.mutate(lambda data:data.update(aiReceiptDay='2026-12-06'))
  self.client.secret=secret
  self.client.handle({'tool':'stocks','action':'configure','symbols':'IBM','credential':'fixture-key'})
  self.assertEqual(self.client.load()['aiReceiptDay'],'2026-12-06')
if __name__=='__main__':unittest.main()
