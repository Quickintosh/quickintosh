"""Independent read-only sales contracts and aggregation; no provider accounts."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import importlib.util,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).parents[1]/'modules/quickintosh/island-shelf'
def module(name):
 spec=importlib.util.spec_from_file_location(name,ROOT/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
sales=module('sales_data');dashboard=module('dashboard_tools')
class SalesTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.client=dashboard.DashboardTools(self.tmp.name);self.client.secret=lambda *a,**k:'key';self.today=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
 def provider(self,responses):
  self.calls=[]
  def get(url,headers=None):
   self.calls.append((url,headers));result=responses.pop(0)
   if isinstance(result,Exception):raise result
   return result
  self.client.get=get
 def stripe(self,identifier='sale',amount=1000,currency='usd',fee=50,age=0,kind='charge'):
  return dict(id=identifier,amount=amount,currency=currency,fee=fee,created=int((self.today-timedelta(days=age)).timestamp()),type=kind)
 def test_minor_units_and_invalid_values(self):
  self.assertEqual(sales.amount(100,'JPY'),100);self.assertEqual(str(sales.amount(1234,'KWD')),'1.234');self.assertEqual(str(sales.amount(1234,'USD')),'12.34')
  for value in ['NaN','Infinity','bad']:
   with self.assertRaises(ValueError):sales.amount(value,'USD')
 def test_stripe_refunds_fees_currency_groups_and_comparison(self):
  self.client.save({'sales':{'excludeFees':True,'currency':'USD','goal':'20'}})
  self.provider([{'data':[self.stripe(),self.stripe('refund',-250,fee=0,kind='refund'),self.stripe('yen',100,'jpy',0),self.stripe('yesterday',500,fee=0,age=1)],'has_more':False}])
  result=sales.query(self.client);usd=next(r for r in result['rows'] if r['title']=='USD')
  self.assertEqual(usd['value'],'7.0');self.assertIn('Yesterday at this time: 5',usd['detail']);self.assertEqual(result['goal']['progress'],.35)
  self.assertEqual([a for a in result['activities'] if not a.get('remove')],[]);self.assertIn('tax',result['note']);self.assertEqual(len(result['orders']),3)
  self.assertEqual(len(result['charts'][0]['today']),25)
 def test_duplicate_page_ids_do_not_double_count(self):
  self.provider([{'data':[self.stripe()],'has_more':True},{'data':[self.stripe()],'has_more':False}]);result=sales.query(self.client)
  self.assertEqual(result['rows'][0]['value'],'10');self.assertIn('starting_after=sale',self.calls[1][0])
 def test_first_load_no_activity_then_new_sale_once(self):
  self.provider([{'data':[self.stripe()],'has_more':False}]);sales.query(self.client)
  self.provider([{'data':[self.stripe(),self.stripe('new',2000)],'has_more':False}]);result=sales.query(self.client);self.assertEqual(len([a for a in result['activities'] if not a.get('remove')]),1);self.assertEqual(result['activities'][0]['value'],'USD 20')
  self.provider([{'data':[self.stripe(),self.stripe('new',2000)],'has_more':False}]);self.assertEqual([a for a in sales.query(self.client)['activities'] if not a.get('remove')],[])
 def test_monitor_ticker_and_one_shot_new_sales(self):
  self.client.save({'sales':{'monitor':True,'currency':'USD'}})
  self.provider([{'data':[self.stripe()],'has_more':False}]);result=sales.query(self.client)
  self.assertTrue(result['monitoring']);self.assertEqual(result['activities'][-1]['id'],'sales-ticker');self.assertEqual(result['activities'][-1]['value'],'USD 10')
  self.assertFalse(any(a['id'].startswith('sale-event-') for a in result['activities']))
 def test_hidden_amounts_suppress_series_goals_and_activity(self):
  self.client.save({'sales':{'hideAmounts':True,'goal':'50'}});self.provider([{'data':[self.stripe()],'has_more':False}]);result=sales.query(self.client)
  self.assertEqual(result['rows'][0]['value'],'••••');self.assertEqual(result['charts'],[]);self.assertIsNone(result['goal']);self.assertEqual([a for a in result['activities'] if not a.get('remove')],[])
  self.assertNotIn('amount',result['rows'][0])
 def test_optional_conversion_uses_inverse_base_quote_rate(self):
  self.client.save({'sales':{'currency':'USD','convertCurrency':True,'goal':'20'}})
  self.provider([{'data':[self.stripe('eur',800,'eur',0)],'has_more':False},[{'date':'2026-12-01','base':'USD','quote':'EUR','rate':.8}]])
  result=sales.query(self.client);self.assertEqual(result['rows'][0]['title'],'USD');self.assertEqual(result['rows'][0]['value'],'10');self.assertEqual(result['goal']['progress'],.5)
  self.assertIn('reference rates',result['note']);self.assertNotIn('key',self.calls[1][0])
 def test_conversion_failure_keeps_original_currencies(self):
  self.client.save({'sales':{'currency':'USD','convertCurrency':True}});self.provider([{'data':[self.stripe('eur',800,'eur',0)],'has_more':False},ValueError('offline')])
  result=sales.query(self.client);self.assertTrue(result['partial']);self.assertEqual(result['rows'][0]['title'],'EUR');self.assertEqual(result['rows'][0]['value'],'8')
 def test_polar_orders_refunds_and_tax(self):
  self.client.save({'sales':{'providers':['polar'],'excludeTax':True,'excludeFees':True}})
  now=self.today.isoformat();self.provider([{'items':[{'id':'one','created_at':now,'paid':True,'currency':'usd','total_amount':1200,'tax_amount':200,'platform_fee_amount':50}],'pagination':{'max_page':1}},{'items':[{'id':'refund','created_at':now,'status':'succeeded','currency':'usd','amount':300,'tax_amount':60}],'pagination':{'max_page':1}}])
  result=sales.query(self.client);self.assertEqual(result['rows'][0]['value'],'6.5');self.assertIn('Bearer key',self.calls[0][1].values())
 def test_lemon_refund_timing_and_test_orders(self):
  self.client.save({'sales':{'providers':['lemon']}});now=self.today.isoformat()
  self.provider([{'data':[{'id':'one','attributes':{'created_at':now,'currency':'usd','total':1200,'tax':200,'status':'partial_refund','refunded_amount':300,'refunded_at':None,'first_order_item':{'product_name':'Editor'}}},{'id':'test','attributes':{'created_at':now,'currency':'usd','total':9999,'status':'paid','test_mode':True}}],'meta':{'page':{'lastPage':1}}}])
  result=sales.query(self.client);self.assertTrue(result['partial']);self.assertEqual(result['rows'][0]['value'],'12');self.assertIn('Refund timing unavailable',result['note']);self.assertEqual(len(result['orders']),1)
 def test_sales_configuration_provider_keys_and_validations(self):
  secrets={};self.client.secret=lambda name,value=None,remove=False:secrets.setdefault(name,value) if value is not None else secrets.get(name,'')
  self.client.handle({'tool':'sales','action':'configure','providers':['stripe','polar'],'credentialProvider':'polar','credential':'polar-private','currency':'USD','goal':'50','excludeFees':True})
  config=self.client.load()['sales'];self.assertEqual(config['providers'],['stripe','polar']);self.assertTrue(config['hideWhileSharing']);self.assertEqual(secrets,{'sales-polar':'polar-private'});self.assertNotIn('polar-private',self.client.path.read_text())
  for values in [{'providers':['unknown']},{'goal':'NaN'},{'goal':'-2'},{'currency':'../../'},{'credentialProvider':'unknown'}]:
   with self.subTest(values=values),self.assertRaises(ValueError):self.client.handle(dict(tool='sales',action='configure',**values))
 def test_failed_provider_is_explicitly_partial(self):
  self.client.save({'sales':{'providers':['stripe','polar']}});self.provider([{'data':[self.stripe()],'has_more':False},ValueError('offline')]);result=sales.query(self.client)
  self.assertTrue(result['partial']);self.assertIn('Polar unavailable',result['note']);self.assertEqual(result['rows'][0]['value'],'10')
 def test_all_providers_unavailable_is_an_error(self):
  self.provider([ValueError('offline')])
  with self.assertRaises(ValueError):sales.query(self.client)
if __name__=='__main__':unittest.main()
