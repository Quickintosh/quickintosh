"""Local calendar CRUD, conflict detection, date validation and task lists."""
from pathlib import Path
from datetime import date
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
from calendar_store import CalendarStore
class CalendarTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.store=CalendarStore(self.tmp.name)
 def tearDown(self):self.store.close();self.tmp.cleanup()
 def event(self,**values):return dict(operation='save',kind='event',title='Design sync',day='2026-12-07',time='15:00',endTime='15:45',**values)
 def test_create_update_delete_survives_restart(self):
  item=self.store.handle(self.event())['entries'][0];self.store.close();self.store=CalendarStore(self.tmp.name);self.assertEqual(self.store.handle({})['entries'][0]['title'],'Design sync')
  updated=self.store.handle(dict(self.event(),id=item['id'],revision=item['revision'],title='Changed'))['entries'][0];self.assertEqual(updated['revision'],2);self.assertEqual(updated['title'],'Changed');self.assertFalse(self.store.handle(dict(operation='delete',id=updated['id'],revision=2))['entries'])
 def test_stale_update_and_delete_cannot_destroy_newer_item(self):
  item=self.store.handle(self.event())['entries'][0];self.store.handle(dict(self.event(),id=item['id'],revision=1,title='Newer'))
  for request in [dict(self.event(),id=item['id'],revision=1,title='Old'),dict(operation='delete',id=item['id'],revision=1)]:
   with self.assertRaises(ValueError):self.store.handle(request)
  self.assertEqual(self.store.handle({})['entries'][0]['title'],'Newer')
 def test_complete_and_reopen_task(self):
  item=self.store.handle(dict(self.event(),kind='task',title='Buy water',priority=3))['entries'][0]
  completed=self.store.handle(dict(operation='complete',id=item['id'],revision=1,completed=True))['entries'][0];self.assertTrue(completed['completed']);self.assertEqual(completed['priority'],3)
  self.assertFalse(self.store.handle(dict(operation='complete',id=item['id'],revision=2,completed=False))['entries'][0]['completed'])
 def test_event_is_not_a_task(self):
  item=self.store.handle(self.event())['entries'][0]
  with self.assertRaises(ValueError):self.store.handle(dict(operation='complete',id=item['id'],revision=1,completed=True))
 def test_invalid_date_time_or_reverse_end_is_rejected_atomically(self):
  for values in [dict(day='2026-02-30'),dict(time='24:00'),dict(endTime='14:59'),dict(endDay='2026-12-06'),dict(priority=True),dict(priority=4),dict(title=''),dict(listId='gone')]:
   with self.subTest(values=values),self.assertRaises(ValueError):self.store.handle(dict(self.event(),**values))
  self.assertFalse(self.store.handle({})['entries'])
 def test_all_day_and_multiday(self):
  self.assertTrue(self.store.handle(dict(self.event(),allDay=True,time='00:00',endTime='00:00'))['entries'][0]['all_day']);self.store.handle(dict(self.event(),endDay='2026-12-08',endTime='08:00'));self.assertEqual(len(self.store.handle({})['entries']),2)
 def test_lists_visibility_retains_entries(self):
  lists=self.store.handle(dict(operation='saveList',name='Work',color='#ffb23e'))['lists'];work=next(x for x in lists if x['name']=='Work')
  self.store.handle(dict(self.event(),listId=work['id']));self.assertFalse(self.store.handle(dict(operation='visibility',id=work['id'],visible=False))['entries']);self.assertEqual(len(self.store.handle(dict(operation='visibility',id=work['id'],visible=True))['entries']),1)
 def test_sql_text_and_unicode_roundtrip(self):
  title="Revisão 👋 '; DROP TABLE entries; --";self.assertEqual(self.store.handle(dict(self.event(),title=title,notes='Olá\nNext line'))['entries'][0]['title'],title);self.assertEqual(len(self.store.handle({})['lists']),1)
 def test_natural_capture_english_portuguese_dates_and_lists(self):
  self.store.handle(dict(operation='saveList',name='Work'))
  for phrase in ['Read tomorrow @Work','Ler amanhã @Work','Ler amanha @Work']:
   parsed=self.store.natural(phrase,date(2026,12,31));self.assertEqual(parsed['day'],'2027-01-01');self.assertNotIn('@',parsed['title']);self.assertNotEqual(parsed['listId'],'personal')
  self.assertEqual(self.store.natural('Read 2027-02-01',date(2026,12,31))['day'],'2027-02-01')
  with self.assertRaises(ValueError):self.store.natural('Read @missing')
 def test_capture_matches_full_list_name_and_preserves_email(self):
  for name in ['Revisão','Revisão Hoje']:
   self.store.handle(dict(operation='saveList',name=name))
  result=self.store.handle(dict(operation='capture',text='Enviar para ana@example.com amanhã @REVISÃO HOJE'))
  entry=result['entries'][0]
  self.assertEqual((entry['title'],entry['list_name']),('Enviar para ana@example.com','Revisão Hoje'))
 def test_capture_persists_real_task(self):
  result=self.store.handle(dict(operation='capture',text='Ler hoje',priority=2));self.assertEqual(result['capturedDay'],date.today().isoformat());self.assertEqual(result['entries'][0]['kind'],'task');self.assertEqual(result['entries'][0]['day'],date.today().isoformat())
if __name__=='__main__':unittest.main()
