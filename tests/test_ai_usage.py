"""Local receipts count events and cumulative usage without saving messages."""
from datetime import datetime,timedelta,timezone
import importlib.util,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('ai_usage',Path(__file__).parents[1]/'modules/quickintosh/island-shelf/ai_usage.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class UsageTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.home=Path(self.temp.name)
 def write(self,kind,events):
  p=self.home/('.codex/sessions' if kind=='codex' else '.claude/projects')/'session.jsonl';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('\n'.join(map(json.dumps,events)));return p
 def test_date_range_uses_delta_not_all_time_counter(self):
  now=datetime.now(timezone.utc);yesterday=now-timedelta(days=1)
  def event(moment,n):return {'timestamp':moment.isoformat(),'payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':n,'output_tokens':n//2}}}}
  self.write('codex',[event(yesterday,100),event(now,120),event(now,120)])
  result=module.scan(self.home,scope='today');self.assertEqual(result['receipt']['inputTokens'],20);self.assertEqual(result['receipt']['outputTokens'],10)
  self.assertEqual(module.scan(self.home)['receipt']['inputTokens'],120)
 def test_words_are_counted_per_message_not_deduplicated_by_text(self):
  now=datetime.now(timezone.utc)
  events=[{'type':'event_msg','timestamp':(now+timedelta(seconds=i)).isoformat(),'payload':{'type':'user_message','message':'yes please'}} for i in range(2)]
  self.write('codex',events);result=module.scan(self.home)
  self.assertEqual(result['receipt']['userWords'],4);self.assertEqual(result['receipt']['activeSeconds'],1)
  self.assertNotIn('yes please',json.dumps(result))
 def test_claude_partial_message_updates_use_maximum(self):
  now=datetime.now(timezone.utc).isoformat()
  self.write('claude',[{'timestamp':now,'message':{'id':'one','role':'assistant','content':[{'text':text}],'usage':{'input_tokens':10,'output_tokens':tokens}}} for text,tokens in [('hello',1),('hello world',2)]])
  result=module.scan(self.home);self.assertEqual(result['receipt']['assistantWords'],2);self.assertEqual(result['receipt']['inputTokens'],10);self.assertEqual(result['receipt']['outputTokens'],2)
 def test_long_idle_gaps_are_not_active_time(self):
  now=datetime.now(timezone.utc)
  self.write('codex',[{'type':'event_msg','timestamp':(now+timedelta(minutes=i)).isoformat(),'payload':{'type':'user_message','message':'hello'}} for i in [0,2,30]])
  result=module.scan(self.home);self.assertEqual(result['receipt']['activeSeconds'],120)
 def test_time_limit_reports_partial(self):
  self.write('codex',[{}]);self.assertTrue(module.scan(self.home,seconds=0)['receipt']['partial'])
 def test_undated_usage_is_excluded_from_today(self):
  self.write('codex',[{'payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':8}}}}])
  self.assertEqual(module.scan(self.home,scope='today')['receipt']['inputTokens'],0)
  self.assertEqual(module.scan(self.home)['receipt']['inputTokens'],8)
if __name__=='__main__':unittest.main()
