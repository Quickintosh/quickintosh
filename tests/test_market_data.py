"""Provider contracts and price-crossing state; no network or real accounts."""
import importlib.util,json,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).parents[1]/'modules/quickintosh/island-shelf'
def module(name):
 s=importlib.util.spec_from_file_location(name,ROOT/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
market=module('market_data');dashboard=module('dashboard_tools')
class MarketTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.client=dashboard.DashboardTools(self.tmp.name);self.client.secret=lambda *args,**kwargs:'secret'
 def response(self,responses):
  self.calls=[]
  def get(url,headers=None):
   self.calls.append((url,headers));value=responses.pop(0)
   if isinstance(value,Exception):raise value
   return value
  self.client.get=get
 def yahoo(self,price=110,previous=100):
  return {'chart':{'result':[{'meta':{'regularMarketPrice':price,'chartPreviousClose':previous,'currency':'USD','regularMarketTime':1700000000,'marketState':'REGULAR'},'indicators':{'quote':[{'close':[100,None,105,110]}]}}]}}
 def expire(self):
  state=self.client.load()
  for value in state.get('stockCache',{}).values():value['fetchedAt']=0;value['retryAfter']=0
  self.client.save(state)
 def test_yahoo_quote_real_series_and_market_state(self):
  self.response([self.yahoo()]);result=market.query(self.client);row=result['rows'][0]
  self.assertEqual(row['value'],'USD 110.00');self.assertEqual(row['change'],10);self.assertEqual(row['chart'],[0,50,100]);self.assertTrue(row['marketOpen'])
  self.assertIn('range=1d',self.calls[0][0]);self.assertEqual(result['activities'],[{'id':'stock-ticker','remove':True}])
 def test_crypto_id_range_and_secret_stays_in_header(self):
  self.client.save({'stocks':{'symbols':['CRYPTO:BITCOIN'],'cryptoKey':True}})
  self.response([[{'current_price':50,'price_change_percentage_24h':-2,'last_updated':'2026-12-01','sparkline_in_7d':{'price':[2,3,5]}}],{'prices':[[1,10],[2,20],[3,15]]}])
  result=market.query(self.client);self.assertEqual(result['rows'][0]['rangeLabel'],'24 hours');self.assertEqual(result['rows'][0]['chart'],[0,100,50])
  self.assertIn('bitcoin',self.calls[0][0]);self.assertNotIn('secret',self.calls[0][0]);self.assertEqual(self.calls[0][1],{'x-cg-demo-api-key':'secret'})
 def test_missing_chart_is_not_fabricated(self):
  self.client.save({'stocks':{'symbols':['IBM'],'provider':'alpha','intraday':False}})
  self.response([{'Global Quote':{'05. price':'20','10. change percent':'1%'}}]);row=market.query(self.client)['rows'][0]
  self.assertEqual(row['chart'],[]);self.assertEqual(row['change'],1)
 def test_opt_in_twelve_fallback_and_real_chronological_series(self):
  self.client.save({'stocks':{'symbols':['IBM'],'twelveKey':True}})
  self.response([ValueError('Yahoo limited'),{'symbol':'IBM','currency':'USD','close':'120.00','percent_change':'2.5','timestamp':1700000000,'is_market_open':True},{'status':'ok','values':[{'datetime':'2026-12-01 15:10:00','close':'120'},{'datetime':'2026-12-01 15:05:00','close':'110'},{'datetime':'2026-12-01 15:00:00','close':'100'}]}])
  row=market.query(self.client)['rows'][0];self.assertEqual(row['provider'],'Twelve Data');self.assertEqual(row['chart'],[0,50,100]);self.assertEqual(row['value'],'USD 120.00');self.assertTrue(row['marketOpen']);self.assertIn('timezone=UTC',self.calls[2][0])
 def test_twelve_missing_series_does_not_discard_valid_quote(self):
  self.client.save({'stocks':{'twelveKey':True}});self.response([ValueError('Yahoo limited'),{'close':'120','is_market_open':False},ValueError('series limited')])
  row=market.query(self.client)['rows'][0];self.assertEqual(row['chart'],[]);self.assertFalse(row['marketOpen']);self.assertFalse(row['stale'])
 def test_twelve_key_stays_in_keyring_and_invalidates_old_cache(self):
  secrets={};self.client.secret=lambda name,value=None,remove=False:secrets.setdefault(name,value) if value is not None else secrets.get(name,'')
  self.client.save({'stockCache':{'IBM':{'quote':{'price':1}}}})
  self.client.handle({'tool':'stocks','action':'configure','symbols':'IBM','twelveCredential':'private-twelve'})
  state=self.client.load();self.assertEqual(secrets,{'stocks-twelve':'private-twelve'});self.assertTrue(state['stocks']['twelveKey']);self.assertNotIn('stockCache',state);self.assertNotIn('private-twelve',self.client.path.read_text())
 def test_fresh_cache_avoids_another_request(self):
  self.response([self.yahoo()]);market.query(self.client);self.client.get=lambda *a,**k:self.fail('Fresh cache should not fetch')
  self.assertEqual(market.query(self.client)['rows'][0]['price'],110)
 def test_failure_keeps_stale_quote_and_respects_backoff(self):
  self.response([self.yahoo()]);market.query(self.client);self.expire();self.response([ValueError('429')])
  result=market.query(self.client);self.assertTrue(result['rows'][0]['stale']);self.assertEqual(result['rows'][0]['price'],110)
  self.client.get=lambda *a,**k:self.fail('Backoff should not fetch');self.assertTrue(market.query(self.client)['rows'][0]['stale'])
 def test_partial_failure_preserves_other_symbol(self):
  self.client.save({'stocks':{'symbols':['IBM','MSFT']}});self.response([self.yahoo(),ValueError('offline')])
  result=market.query(self.client);self.assertEqual(result['rows'][0]['price'],110);self.assertEqual(result['rows'][1]['value'],'Unavailable')
 def test_price_alert_only_on_crossing_and_once(self):
  self.client.save({'stocks':{'symbols':['IBM']}});self.client.handle({'tool':'stocks','action':'saveAlert','symbol':'IBM','mode':'above','threshold':100})
  self.response([self.yahoo(90)]);first=market.query(self.client);self.assertFalse(first['alerts'][0]['fired'])
  self.expire();self.response([self.yahoo(110)]);second=market.query(self.client);self.assertTrue(second['alerts'][0]['fired']);self.assertEqual(len([a for a in second['activities'] if a.get('title')=='IBM · Price alert']),1)
  third=market.query(self.client);self.assertFalse(any(a.get('title')=='IBM · Price alert' for a in third['activities']))
 def test_existing_above_threshold_does_not_spam_on_first_poll(self):
  self.client.save({'stocks':{'symbols':['IBM']}});self.client.handle({'tool':'stocks','action':'saveAlert','symbol':'IBM','mode':'above','threshold':100})
  self.response([self.yahoo(110)]);result=market.query(self.client);self.assertFalse(result['alerts'][0]['fired'])
 def test_ticker_only_while_regular_market_open(self):
  self.client.save({'stocks':{'symbols':['IBM'],'ticker':'IBM','monitor':True}});self.response([self.yahoo()]);result=market.query(self.client)
  self.assertTrue(result['monitoring']);self.assertEqual(result['activities'][-1]['id'],'stock-ticker');self.assertEqual(result['activities'][-1]['value'],'+10.00%')
  self.expire();closed=self.yahoo();closed['chart']['result'][0]['meta']['marketState']='CLOSED';self.response([closed]);self.assertTrue(market.query(self.client)['activities'][-1]['remove'])
 def test_alert_rearm_delete_and_validation(self):
  self.client.save({'stocks':{'symbols':['IBM']}});r=self.client.handle({'tool':'stocks','action':'saveAlert','symbol':'IBM','mode':'below','threshold':'90'});identifier=r['alerts'][0]['id']
  self.assertEqual(self.client.handle({'tool':'stocks','action':'rearmAlert','id':identifier})['alerts'][0]['previous'],None)
  self.assertEqual(self.client.handle({'tool':'stocks','action':'deleteAlert','id':identifier})['alerts'],[])
  for event in [{'symbol':'EVIL','mode':'above','threshold':1},{'symbol':'IBM','mode':'above','threshold':'NaN'},{'symbol':'IBM','mode':'unknown','threshold':2}]:
   with self.subTest(event=event),self.assertRaises(ValueError):self.client.handle(dict(tool='stocks',action='saveAlert',**event))
 def test_series_never_emits_nonfinite_values(self):
  self.assertEqual(market.series([None,float('nan'),'bad']),[]);self.assertEqual(market.series([3,3]),[50,50]);self.assertEqual(len(market.series(range(1000))),120)
 def test_symbols_allow_indices_and_explicit_coin_ids(self):
  self.assertEqual(market.symbols('^NSEI,RELIANCE.NS,crypto:bitcoin'),['^NSEI','RELIANCE.NS','CRYPTO:BITCOIN'])
  for value in ['../passwd','CRYPTO:','https://example.test']:
   with self.assertRaises(ValueError):market.symbols(value)
if __name__=='__main__':unittest.main()
