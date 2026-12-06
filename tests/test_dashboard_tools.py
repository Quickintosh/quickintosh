"""Offline adapter contracts; no provider accounts, keyring or network required."""
import importlib.util
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location('dashboard_tools',Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf/dashboard_tools.py')
mod=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(mod)

class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.tool=mod.DashboardTools(self.tmp.name);self.secrets={};self.calls=[]
        def secret(name,value=None,remove=False):
            if remove:self.secrets.pop(name,None)
            elif value is not None:self.secrets[name]=value
            return self.secrets.get(name,'') if value is None else ''
        self.tool.secret=secret
    def provider(self,responses):
        def get(url,headers=None):
            self.calls.append((url,headers));return responses.pop(0)
        self.tool.get=get
    def test_license_roundtrip_keeps_secret_out_of_preferences(self):
        r=self.tool.handle({'tool':'keys','action':'saveLicense','name':'Editor','credential':'private-product-key'})
        item=r['rows'][0];self.assertNotIn('private-product-key',self.tool.path.read_text())
        self.assertEqual(self.tool.path.stat().st_mode&0o777,0o600)
        self.assertEqual(self.tool.handle({'tool':'keys','action':'revealLicense','id':item['id']})['secret'],'private-product-key')
        self.assertEqual(self.tool.handle({'tool':'keys','action':'deleteLicense','id':item['id']})['rows'],[])
        self.assertEqual(self.secrets,{})
    def test_license_metadata_edit_preserves_existing_product_key(self):
        result=self.tool.handle({'tool':'keys','action':'saveLicense','name':'Editor','credential':'private-license','vendor':'Example','email':'buyer@example.test','url':'https://example.test/download','currency':'USD','paid':'25','retail':'50'})
        item=result['rows'][0];identifier=item['id']
        self.assertEqual(item['paid'],'25.00');self.assertEqual(item['retail'],'50.00')
        self.assertIn('USD paid 25.00 / retail 50.00',result['summary'])
        result=self.tool.handle({'tool':'keys','action':'saveLicense','id':identifier,'name':'Editor Pro','credential':'','notes':'Purchase receipt is stored locally.'})
        self.assertEqual(result['rows'][0]['title'],'Editor Pro');self.assertEqual(result['rows'][0]['vendor'],'Example')
        self.assertEqual(self.secrets['license-'+identifier],'private-license')
        self.assertNotIn('private-license',self.tool.path.read_text())
    def test_license_prices_and_links_are_validated_before_secret_write(self):
        for extra in [{'paid':'NaN'},{'paid':'-1'},{'retail':'Infinity'},{'url':'javascript:alert(1)'},{'currency':'BAD-CURRENCY'}]:
            with self.subTest(extra=extra),self.assertRaises(ValueError):self.tool.handle(dict(tool='keys',action='saveLicense',name='Editor',credential='never-saved',**extra))
        self.assertEqual(self.secrets,{})
    def test_refresh_interval_is_validated(self):
        with self.assertRaises(ValueError):self.tool.configure('openrouter',{'refreshSeconds':-1,'credential':'never-saved'})
        self.assertEqual(self.secrets,{})
        self.tool.configure('openrouter',{'refreshSeconds':300,'credential':'saved'})
        self.assertEqual(self.tool.configuration('openrouter')['configuration']['refreshSeconds'],300)
    def test_unknown_or_corrupt_license_cannot_read_keyring(self):
        self.tool.save({'keys':[{'id':'../../secret','name':'Bad'}]})
        with self.assertRaises(ValueError):self.tool.handle({'tool':'keys','action':'revealLicense','id':'../../secret'})
    def test_configuration_only_stores_nonsecret_fields(self):
        self.tool.handle({'tool':'stocks','action':'configure','symbols':'ibm, msft','credential':'secret-api-key'})
        self.assertEqual(self.tool.load()['stocks']['symbols'],['IBM','MSFT'])
        self.assertNotIn('secret-api-key',self.tool.path.read_text());self.assertEqual(self.secrets['stocks'],'secret-api-key')
        self.tool.handle({'tool':'stocks','action':'configure','symbols':'IBM','credential':''})
        self.assertEqual(self.secrets['stocks'],'secret-api-key')
    def test_plane_address_validation(self):
        for address in ['http://example.org','https://u:p@example.org','file:///etc/passwd','https://example.org?key=secret']:
            with self.subTest(address=address),self.assertRaises(ValueError):self.tool.base_url(address)
        self.assertEqual(self.tool.base_url('http://127.0.0.1:8000/'),'http://127.0.0.1:8000')
    def test_assigned_plane_tasks(self):
        self.tool.configure('plane',{'base':'https://api.plane.so','workspace':'team','project':'project-1','credential':'plane-secret'})
        self.provider([{'id':'me-1'},{'results':[{'name':'Task','state_detail':{'name':'Todo'}}]}])
        r=self.tool.handle({'tool':'plane'});self.assertEqual(r['rows'][0]['value'],'Todo')
        self.assertIn('assignees=me-1',self.calls[1][0]);self.assertEqual(self.calls[0][1],{'X-API-Key':'plane-secret'})
    def test_plane_baseline_new_assignment_pins_and_acknowledgement(self):
        self.tool.configure('plane',{'base':'https://api.plane.so','workspace':'team','project':'project-1','credential':'key'})
        def query(tasks):
            self.provider([{'id':'me'},{'results':tasks}]);return self.tool.handle({'tool':'plane'})
        first=query([{'id':'old','name':'Existing','state_detail':{'name':'Todo'}}])
        self.assertEqual(first['notifyTasks'],[])
        self.assertEqual(self.tool.handle({'tool':'plane','action':'pinTask','id':'old'})['pinnedIds'],['old'])
        second=query([{'id':'old','name':'Existing'},{'id':'new','name':'New assignment'}])
        self.assertEqual(second['notifyTasks'],['new']);self.assertEqual(second['newTasks'],['new'])
        self.assertTrue(next(r for r in second['rows'] if r['id']=='old')['pinned'])
        third=query([{'id':'old','name':'Existing'},{'id':'new','name':'New assignment'}])
        self.assertEqual(third['notifyTasks'],[]);self.assertEqual(third['newTasks'],['new'])
        self.tool.handle({'tool':'plane','action':'readTasks'})
        self.assertEqual(self.tool.load()['planeState']['unread'],[])
    def test_plane_workspace_query_collects_projects(self):
        self.tool.configure('plane',{'base':'https://api.plane.so','workspace':'team','project':'','credential':'key'})
        self.provider([{'id':'me'},{'results':[{'id':'p1','name':'First'},{'id':'p2','name':'Second'}]},{'results':[{'id':'one','name':'Task one'}]},{'results':[{'id':'two','name':'Task two'}]}])
        result=self.tool.handle({'tool':'plane'});self.assertEqual({r['project'] for r in result['rows']},{'First','Second'})
        self.assertEqual(len(self.calls),4)
    def test_openrouter_usage_remaining(self):
        self.secrets['openrouter']='key';self.provider([{'data':{'usage':12,'limit':10,'usage_daily':2}}])
        rows=self.tool.handle({'tool':'openrouter'})['rows'];self.assertIn({'title':'Remaining limit','value':'USD 0.0000'},rows)
        self.assertEqual(self.calls[0][1]['Authorization'],'Bearer key')
        self.assertEqual(self.calls[0][0],'https://openrouter.ai/api/v1/key')
    def test_openrouter_management_key_account_and_selected_key(self):
        self.secrets['openrouter']='management-key'
        responses=[{'data':{'is_management_key':True}},{'data':{'total_credits':100,'total_usage':25}},{'data':[{'hash':'key-id','name':'Studio','usage':10,'usage_daily':2,'usage_weekly':5,'usage_monthly':10,'limit':20}]}]
        self.provider(list(responses));result=self.tool.handle({'tool':'openrouter'})
        self.assertEqual(result['scopes'],[{'id':'account','title':'All keys'},{'id':'key-id','title':'Studio'}])
        self.assertEqual(result['rows'][0],{'title':'Available credits','value':'USD 75.0000'})
        self.assertEqual(result['progress'],.25)
        self.provider(list(responses));result=self.tool.handle({'tool':'openrouter','scope':'key-id'})
        self.assertEqual(result['label'],'Studio');self.assertEqual(result['progress'],.5)
        self.assertIn({'title':'Remaining limit','value':'USD 10.0000'},result['rows'])
    def test_openrouter_card_fields_and_missing_periods(self):
        self.secrets['openrouter']='key';self.provider([{'data':{'usage':25,'limit':100,'usage_daily':2,'usage_weekly':9,'usage_monthly':25}}])
        result=self.tool.handle({'tool':'openrouter'});self.assertEqual((result['balance'],result['used'],result['limit']),(75,25,100));self.assertEqual(result['periods'],{'today':2,'week':9,'month':25});self.assertTrue(result['updatedAt'])
        self.provider([{'data':{'usage':3}}]);result=self.tool.handle({'tool':'openrouter'});self.assertIsNone(result['balance']);self.assertIsNone(result['limit']);self.assertIsNone(result['periods']['month'])
    def test_openrouter_rejects_nonfinite_primary_amounts(self):
        self.secrets['openrouter']='key'
        for data in [{'usage':float('nan')},{'usage':float('inf')},{'usage':1,'limit':float('inf')}]:
            self.provider([{'data':data}])
            with self.subTest(data=data),self.assertRaises(ValueError):self.tool.handle({'tool':'openrouter'})
    def test_stock_quote_and_rate_limit(self):
        self.tool.save({'stocks':{'symbols':['IBM'],'provider':'alpha','intraday':False}})
        self.secrets['stocks']='key';self.provider([{'Global Quote':{'05. price':'123.45','07. latest trading day':'2026-12-01'}}])
        self.assertEqual(self.tool.handle({'tool':'stocks'})['rows'][0]['value'],'123.45')
        state=self.tool.load();state['stockCache']['IBM']['fetchedAt']=0;self.tool.save(state)
        self.provider([{'Information':'Limit reached'}])
        result=self.tool.handle({'tool':'stocks'});self.assertTrue(result['rows'][0]['stale']);self.assertIn('rate limited',result['rows'][0]['error'])
    def test_stripe_refunds_currencies_and_pagination(self):
        self.secrets['sales']='key';self.provider([
            {'data':[{'id':'one','created':int(mod.datetime.now(mod.timezone.utc).timestamp()),'type':'charge','currency':'usd','amount':1000}],'has_more':True},
            {'data':[{'id':'two','created':int(mod.datetime.now(mod.timezone.utc).timestamp()),'type':'refund','currency':'usd','amount':-250},{'id':'yen','created':int(mod.datetime.now(mod.timezone.utc).timestamp()),'type':'charge','currency':'jpy','amount':100},{'type':'payout','currency':'usd','amount':-1000}],'has_more':False}])
        rows=self.tool.handle({'tool':'sales'})['rows'];self.assertEqual([(row['title'],Decimal(row['value'])) for row in rows],[('JPY',Decimal('100')),('USD',Decimal('7.50'))])
        self.assertIn('starting_after=one',self.calls[1][0])
    def test_redirect_cannot_forward_credentials_to_another_origin(self):
        request=mod.Request('https://api.provider.example/account',headers={'Authorization':'Bearer secret'})
        for target in ['https://attacker.example/leak','http://api.provider.example/account']:
            with self.assertRaises(ValueError):mod.SameOriginRedirect().redirect_request(request,None,302,'redirect',{},target)
    def test_provider_errors_do_not_echo_secrets(self):
        with patch.object(mod,'urlopen',side_effect=RuntimeError('SECRET in URL')):
            with self.assertRaises(ValueError) as error:self.tool.get('https://provider.invalid?apikey=SECRET')
        self.assertNotIn('SECRET',str(error.exception))
    def test_malformed_provider_payloads(self):
        for tool in ['stocks','openrouter','sales','plane']:
            self.secrets[tool]='key'
            if tool=='plane':self.tool.configure(tool,{'workspace':'team','project':'proj','credential':'key'})
            self.provider([[]])
            with self.subTest(tool=tool),self.assertRaises(ValueError):self.tool.handle({'tool':tool})
    def test_local_usage_deduplicates_cumulative_events(self):
        home=Path(self.tmp.name);codex=home/'.codex/sessions';codex.mkdir(parents=True)
        events=[{'payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':n,'output_tokens':n//2}}}} for n in [10,20,20]]
        (codex/'session.jsonl').write_text('\n'.join(map(json.dumps,events)))
        claude=home/'.claude/projects';claude.mkdir(parents=True)
        event={'message':{'id':'same','usage':{'input_tokens':3,'output_tokens':2}}}
        (claude/'session.jsonl').write_text(json.dumps(event)+'\n'+json.dumps(event))
        with patch.object(mod.Path,'home',return_value=home):rows=self.tool.ai_stats()['rows']
        self.assertEqual([row['value'] for row in rows[:3]],['2','23','12'])
    def test_nonobject_request_and_unknown_actions(self):
        for event in [[],{'tool':'unknown'},{'tool':'stocks','action':'buy'},{'tool':'aiStats','action':'configure','credential':'secret'}]:
            with self.subTest(event=event),self.assertRaises(ValueError):self.tool.handle(event)

if __name__=='__main__':unittest.main()
