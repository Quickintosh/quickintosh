from datetime import datetime,timedelta,date,timezone
import importlib.util
import json
import math
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('activity',Path(__file__).resolve().parents[1]/'modules/quickintosh/activity/activity.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

class ActivityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.state=Path(self.tmp.name);self.store=a.ActivityStore(self.state);self.prefs={'enabled':True};self.start=datetime.combine(date.today(),datetime.min.time()).timestamp()+9*3600
    def record(self,start,end,app='editor',**extra):
        return self.store.sample(dict(start=start,end=end,app=app,**extra),self.prefs,now=end)
    def summary(self,**args):return self.store.summary(args,self.prefs)
    def test_heartbeat_merge_gaps_switches_and_overlap(self):
        self.record(self.start,self.start+10);self.record(self.start+10,self.start+20);self.record(self.start+18,self.start+25)
        self.record(self.start+25,self.start+35,'browser');self.record(self.start+45,self.start+55,'browser')
        report=self.summary();self.assertEqual(report['total'],45);self.assertEqual(report['sessions'],3)
        self.assertEqual(sum(d['seconds'] for d in report['days']),45);self.assertEqual(sum(report['hours']),45)
    def test_away_time_is_not_application_usage(self):
        self.record(self.start,self.start+10);self.record(self.start+10,self.start+20,status='idle')
        report=self.summary();self.assertEqual(report['total'],10);self.assertEqual(report['idle'],10)
        self.assertEqual(len(report['apps']),1);self.assertEqual(len(report['timeline']),1)
    def test_off_pause_exclusions_and_title_opt_in(self):
        self.prefs['enabled']=False;self.assertFalse(self.record(self.start,self.start+10)['recorded'])
        self.prefs.update(enabled=True,paused=True);self.assertFalse(self.record(self.start,self.start+10)['recorded'])
        self.prefs.update(paused=False,excludedApps=['editor']);self.assertFalse(self.record(self.start,self.start+10)['recorded'])
        self.prefs['excludedApps']=[];self.record(self.start,self.start+10,title='private title')
        self.assertEqual(self.summary()['timeline'][0]['title'],'')
        self.prefs['recordTitles']=True;self.record(self.start+10,self.start+20,title='allowed title')
        self.assertEqual(self.summary()['timeline'][0]['title'],'allowed title')
        self.prefs['recordTitles']=False;self.store.privacy(self.prefs)
        with self.store.connection() as db:self.assertEqual(db.execute('SELECT count(*) FROM events WHERE title!=""').fetchone()[0],0)
    def test_cross_midnight_filtering_and_category(self):
        midnight=datetime.combine(date.today(),datetime.min.time()).timestamp()
        self.record(midnight-10,midnight+10)
        report=self.summary();self.assertEqual(report['total'],10)
        week=self.summary(days=7);self.assertEqual(week['total'],20);self.assertEqual(len(week['days']),7)
        self.prefs['categories']={'editor':'work'};self.assertEqual(self.summary()['categories'][0]['seconds'],10)
        self.assertEqual(self.summary(app='unknown')['total'],0)
    def test_automatic_categories_percentages_and_manual_override(self):
        class Catalog:
            def resolve(self, app):
                return {'categories':{'chat':['Network','InstantMessaging'],'music':['AudioVideo','Player'],'editor':['Development'],'browser':['Network','WebBrowser']}.get(app,[])}
        for index,app in enumerate(['chat','music','editor','browser']):
            self.record(self.start+index*10,self.start+(index+1)*10,app)
        report=self.store.summary({},self.prefs,Catalog())
        self.assertEqual({row['app']:row['category'] for row in report['apps']},
                         {'chat':'communication','music':'entertainment','editor':'work','browser':'other'})
        self.assertEqual([row['percent'] for row in report['categories']],[25,25,25,25])
        self.assertEqual(sum(row['seconds'] for row in report['categories']),report['total'])
        self.prefs['categories']={'chat':'other','music':'work'}
        report=self.store.summary({},self.prefs,Catalog())
        self.assertEqual({row['app']:row['category'] for row in report['apps']}['chat'],'other')
        self.assertEqual(report['categories'][0]['percent'],50)
        self.store.clear()
        self.assertEqual(sum(row['percent'] for row in self.store.summary({},self.prefs,Catalog())['categories']),0)

    def test_hour_buckets_across_dst_transitions(self):
        previous=os.environ.get('TZ')
        try:
            for zone,day,expected in [('America/New_York','2026-11-01',[3600,7200,3600,3600]),('America/New_York','2026-03-08',[3600,3600,0,3600]),('Australia/Lord_Howe','2026-04-05',[3600,5400,3600,3600])]:
                zonefile=next((root/zone for root in [Path('/etc/zoneinfo'),Path('/usr/share/zoneinfo')] if (root/zone).is_file()),None)
                os.environ['TZ']=':'+str(zonefile) if zonefile else zone;time.tzset();self.store.clear()
                start=datetime.fromisoformat(day+'T00:00').timestamp();end=datetime.fromisoformat(day+'T04:00').timestamp()
                with self.store.connection() as db:db.execute('INSERT INTO events(start,end,app) VALUES(?,?,?)',(start,end,'editor'))
                report=self.summary(date=day)
                self.assertEqual(report['hours'][:4],expected,zone)
                self.assertEqual(sum(report['hours']),end-start)
        finally:
            if previous is None:os.environ.pop('TZ',None)
            else:os.environ['TZ']=previous
            time.tzset()

    def test_invalid_samples_and_suspend_gaps_are_rejected(self):
        for start,end in [(0,float('nan')),(self.start,self.start+300),(self.start,self.start-1)]:
            with self.assertRaises(ValueError):self.record(start,end)
        with self.assertRaises(ValueError):self.store.sample({'start':self.start,'end':self.start+10,'app':'x'},self.prefs,now=self.start+500)
        self.assertFalse(self.store.path.exists())
    def test_legacy_totals_are_kept_without_inventing_timeline(self):
        (self.state/'usage.json').write_text(json.dumps({date.today().isoformat():{'editor':120}}))
        report=self.summary();self.assertEqual(report['total'],120);self.assertEqual(report['legacySeconds'],120);self.assertEqual(report['timeline'],[])
    def test_exclusion_also_removes_legacy_totals(self):
        (self.state/'usage.json').write_text(json.dumps({date.today().isoformat():{'editor':120,'browser':60}}))
        self.record(self.start,self.start+10)
        self.prefs['excludedApps']=['editor'];self.store.privacy(self.prefs)
        report=self.summary();self.assertEqual(report['total'],60)
        self.assertEqual([item['app'] for item in report['apps']],['browser'])
    def test_export_is_bounded_and_activitywatch_compatible(self):
        self.record(self.start,self.start+10,title='secret');self.record(self.start+10,self.start+20,status='idle')
        target=self.state/'export.json';result=self.store.export({'path':str(target)},self.prefs)
        data=json.loads(target.read_text());self.assertEqual(result['events'],1)
        self.assertEqual(data['buckets']['quickintosh-window']['type'],'currentwindow')
        event=data['buckets']['quickintosh-window']['events'][0];self.assertEqual(event['duration'],10);self.assertEqual(event['data'],{'app':'editor','title':''})
        self.assertEqual(datetime.fromisoformat(event['timestamp']).utcoffset(),timedelta(0))
        self.assertEqual(data['buckets']['quickintosh-afk']['events'][-1]['data']['status'],'afk')
        self.assertEqual(target.stat().st_mode & 0o777,0o600)
        with self.assertRaises(ValueError):self.store.export({'path':'relative.json'},self.prefs)
    def test_retention_and_erase(self):
        with self.store.connection() as db:db.execute('INSERT INTO events(start,end,app) VALUES(?,?,?)',(time.time()-100*86400,time.time()-100*86400+10,'old'))
        self.store.privacy({'retentionDays':30});self.assertEqual(self.summary(days=30)['total'],0)
        self.record(self.start,self.start+10);self.store.clear();self.assertEqual(self.summary()['total'],0)
    def test_timeline_bound_and_half_hour_timezone(self):
        for i in range(220):self.record(self.start+i*2,self.start+i*2+1,app=str(i%2))
        report=self.summary();self.assertTrue(report['timelineLimited']);self.assertEqual(len(report['timeline']),200);self.assertEqual(report['total'],220)
        old=os.environ.get('TZ')
        try:
            os.environ['TZ']='Asia/Kolkata';time.tzset();self.store.clear()
            start=datetime.combine(date.today(),datetime.min.time()).timestamp()+9*3600+59*60+50
            self.record(start,start+20);report=self.summary();self.assertEqual(report['hours'][9],10);self.assertEqual(report['hours'][10],10)
        finally:
            if old is None:os.environ.pop('TZ',None)
            else:os.environ['TZ']=old
            time.tzset()

if __name__=='__main__':unittest.main()
