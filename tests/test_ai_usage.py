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
 def test_daily_scope_is_exact_and_date_strip_remains_available(self):
  now=datetime.now().astimezone();yesterday=now-timedelta(days=1)
  self.write('codex',[{'timestamp':moment.isoformat(),'type':'event_msg','payload':{'type':'user_message','message':'private words'}} for moment in [yesterday,now]])
  result=module.scan(self.home,scope=yesterday.date().isoformat());self.assertEqual(result['receipt']['userWords'],2);self.assertEqual(len(result['days']),1);self.assertEqual(len(result['availableDays']),2);self.assertNotIn('private words',json.dumps(result))
 def test_git_coauthor_metadata_counts_only_local_session_repositories(self):
  import subprocess
  repo=self.home/'project';repo.mkdir()
  def git(*args):return subprocess.run(['git','-C',str(repo),*args],check=True,capture_output=True,text=True)
  git('init');git('config','user.name','Fixture');git('config','user.email','fixture@example.test')
  git('commit','--allow-empty','-m','First commit')
  git('commit','--allow-empty','-m','Assisted commit\n\nCo-authored-by: Claude <fixture-ai@example.test>')
  stamp=datetime.now().astimezone().isoformat()
  self.write('codex',[{'type':'session_meta','timestamp':stamp,'payload':{'cwd':str(repo)}}])
  result=module.scan(self.home);self.assertEqual(result['git']['commits'],2);self.assertEqual(result['git']['aiCoauthoredCommits'],1);self.assertEqual(result['git']['repositories'],1)
  serialized=json.dumps(result);self.assertNotIn('fixture-ai@example.test',serialized);self.assertNotIn('Assisted commit',serialized);self.assertNotIn(str(repo),serialized)
 def test_outside_home_git_candidate_is_not_read(self):
  result=module.git_counts(self.home,{'/etc','/tmp'});self.assertEqual(result['repositories'],0)
 def test_rewards_have_dated_evidence_and_bounded_progress(self):
  stamps=module.milestones({'2026-12-01':dict(activeSeconds=4000,assistantWords=1200,output=15000)})
  silver=[s for s in stamps if s['tier']=='Silver'];self.assertTrue(all(s['earnedOn']=='2026-12-01' for s in silver));self.assertTrue(all(0<=s['progress']<=1 for s in stamps));self.assertTrue(all(not s['earnedOn'] for s in stamps if s['tier']=='Platinum'))
 def test_prompts_tool_calls_and_model_come_from_metadata(self):
  now=datetime.now().astimezone().isoformat()
  events=[{'timestamp':now,'type':'turn_context','payload':{'model':'codex-test'}},{'timestamp':now,'type':'event_msg','payload':{'type':'user_message','id':'prompt','message':'private request'}},{'timestamp':now,'type':'event_msg','payload':{'type':'user_message','id':'prompt','message':'private request'}},{'timestamp':now,'type':'response_item','payload':{'type':'function_call','call_id':'tool-1','arguments':'private command'}},{'timestamp':now,'type':'response_item','payload':{'type':'function_call','call_id':'tool-1','arguments':'private command'}},{'timestamp':now,'payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':20,'output_tokens':10}}}}]
  self.write('codex',events);result=module.scan(self.home);rows={r['title']:r['value'] for r in result['rows']}
  self.assertEqual(rows['Prompts'],'1');self.assertEqual(rows['Tool calls'],'1');self.assertEqual(rows['Most used recorded model'],'codex-test');self.assertNotIn('private command',json.dumps(result));self.assertNotIn('private request',json.dumps(result))
 def test_claude_tool_blocks_deduplicate_partial_messages(self):
  now=datetime.now().astimezone().isoformat();event={'timestamp':now,'message':{'id':'assistant-1','role':'assistant','model':'claude-test','content':[{'type':'tool_use','id':'call-1','input':{'secret':'not returned'}}],'usage':{'input_tokens':10,'output_tokens':5}}}
  self.write('claude',[event,event]);rows={r['title']:r['value'] for r in module.scan(self.home)['rows']};self.assertEqual(rows['Tool calls'],'1');self.assertEqual(rows['Most used recorded model'],'claude-test')
 def test_time_limit_reports_partial(self):
  self.write('codex',[{}]);self.assertTrue(module.scan(self.home,seconds=0)['receipt']['partial'])
 def test_undated_usage_is_excluded_from_today(self):
  self.write('codex',[{'payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':8}}}}])
  self.assertEqual(module.scan(self.home,scope='today')['receipt']['inputTokens'],0)
  self.assertEqual(module.scan(self.home)['receipt']['inputTokens'],8)
if __name__=='__main__':unittest.main()
