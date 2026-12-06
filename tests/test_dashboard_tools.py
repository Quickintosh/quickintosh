"""Offline adapter contracts; no provider accounts, keyring or network required."""
import importlib.util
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
    def test_openrouter_usage_remaining(self):
        self.secrets['openrouter']='key';self.provider([{'data':{'usage':12,'limit':10,'usage_daily':2}}])
        rows=self.tool.handle({'tool':'openrouter'})['rows'];self.assertIn({'title':'Remaining limit','value':'USD 0.0000'},rows)
        self.assertEqual(self.calls[0][1]['Authorization'],'Bearer key')
    def test_stock_quote_and_rate_limit(self):
        self.secrets['stocks']='key';self.provider([{'Global Quote':{'05. price':'123.45','07. latest trading day':'2026-12-01'}}])
        self.assertEqual(self.tool.handle({'tool':'stocks'})['rows'][0]['value'],'123.45')
        self.provider([{'Information':'Limit reached'}])
        with self.assertRaises(ValueError):self.tool.handle({'tool':'stocks'})
    def test_stripe_refunds_currencies_and_pagination(self):
        self.secrets['sales']='key';self.provider([
            {'data':[{'id':'one','type':'charge','currency':'usd','amount':1000}],'has_more':True},
            {'data':[{'id':'two','type':'refund','currency':'usd','amount':-250},{'type':'charge','currency':'jpy','amount':100},{'type':'payout','currency':'usd','amount':-1000}],'has_more':False}])
        rows=self.tool.handle({'tool':'sales'})['rows'];self.assertEqual(rows,[{'title':'JPY','value':'100'},{'title':'USD','value':'7.50'}])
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
        self.assertEqual([row['value'] for row in rows],['2','23','12'])
    def test_nonobject_request_and_unknown_actions(self):
        for event in [[],{'tool':'unknown'},{'tool':'stocks','action':'buy'},{'tool':'aiStats','action':'configure','credential':'secret'}]:
            with self.subTest(event=event),self.assertRaises(ValueError):self.tool.handle(event)

if __name__=='__main__':unittest.main()
