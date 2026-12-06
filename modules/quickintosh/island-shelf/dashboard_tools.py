"""Read-only Linux shelf adapters. Secrets live in Secret Service, never JSON.
The worker accepts one JSON request on stdin and returns one UI response.
No trading, payments, task mutation, uploads or account creation are performed.
"""
from pathlib import Path
from datetime import datetime, timezone
import json, os, re, shutil, subprocess, sys, time, tempfile
from urllib.parse import urlencode, urlparse, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler

class SameOriginRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old=urlparse(req.full_url);new=urlparse(newurl)
        if (old.scheme,old.hostname,old.port)!=(new.scheme,new.hostname,new.port):
            raise ValueError('Cross-origin provider redirects are not allowed.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def urlopen(request,timeout):
    return build_opener(SameOriginRedirect()).open(request,timeout=timeout)

TOOLS={'keys','openrouter','aiStats','plane','stocks','sales'}

def mapping(value):
    if not isinstance(value,dict):raise ValueError('Invalid provider response.')
    return value

class DashboardTools:
    def __init__(self, root=None):
        self.root=Path(root or Path.home()/'.local/state/quickintosh/dashboard-tools')
        self.path=self.root/'preferences.json'
    def load(self):
        try:
            value=json.loads(self.path.read_text());return value if isinstance(value,dict) else {}
        except (OSError,ValueError):return {}
    def save(self, data):
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        descriptor,name=tempfile.mkstemp(prefix='.preferences-',dir=self.root)
        tmp=Path(name)
        try:
            with os.fdopen(descriptor,'w') as file:json.dump(data,file)
            tmp.replace(self.path)
        finally:
            tmp.unlink(missing_ok=True)
    def secret(self, tool, value=None, remove=False):
        binary=shutil.which('secret-tool')
        if not binary:raise ValueError('Secret Service is unavailable. Install libsecret and unlock your login keyring.')
        args=[binary]
        if remove:args+=['clear']
        elif value is None:args+=['lookup']
        else:args+=['store','--label=Quickintosh shelf '+tool]
        args+=['application','quickintosh-shelf','item',tool]
        try:r=subprocess.run(args,input=value,text=True,capture_output=True,timeout=10)
        except subprocess.TimeoutExpired:raise ValueError('Unlock your login keyring before saving credentials.') from None
        if value is not None and r.returncode:raise ValueError('The login keyring did not save the credential.')
        return r.stdout.strip() if value is None and not remove else ''
    def get(self, url, headers=None):
        # Only adapters construct URLs; no arbitrary URL fetch action is exposed.
        request=Request(url,headers=dict({'User-Agent':'Quickintosh-Shelf/1.0','Accept':'application/json'},**(headers or {})))
        try:
            with urlopen(request,timeout=12) as response:
                raw=response.read(2_000_001)
                if len(raw)>2_000_000:raise ValueError('Provider response is too large.')
                return json.loads(raw)
        except Exception:
            # Do not echo URLs, provider bodies or exception strings: some
            # providers require their API key in the query string.
            raise ValueError('Provider request failed. Check the connection, API key and permissions.') from None
    @staticmethod
    def base_url(value):
        value=str(value).strip().rstrip('/');parsed=urlparse(value)
        local=parsed.hostname in ('localhost','127.0.0.1','::1')
        if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or (parsed.scheme!='https' and not(local and parsed.scheme=='http')):
            raise ValueError('Use an HTTPS provider address, or HTTP on localhost.')
        return value
    def configure(self, tool, event):
        data=self.load();previous=mapping(data.get(tool,{}))
        fields={}
        if tool=='plane':
            fields['base']=self.base_url(event.get('base','https://api.plane.so'))
            fields['workspace']=str(event.get('workspace','')).strip()
            fields['project']=str(event.get('project','')).strip()
            for key in ['workspace','project']:
                if key=='project' and not fields[key]:continue
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',fields[key]):raise ValueError('Enter a valid workspace and project ID.')
        if tool=='stocks':
            symbols=[s.strip().upper() for s in str(event.get('symbols','IBM')).split(',') if s.strip()]
            if not 1<=len(symbols)<=5 or any(not re.fullmatch(r'[A-Z0-9.:-]{1,25}',s) for s in symbols):raise ValueError('Enter one to five ticker symbols separated by commas.')
            fields['symbols']=symbols
        credential=str(event.get('credential','')).strip()
        if credential:self.secret(tool,credential)
        data[tool]=dict(previous,**fields);self.save(data)
        return {'message':'Configuration saved.'}
    def configuration(self, tool):
        config=mapping(self.load().get(tool,{}))
        return {'configuration':config,'keyringAvailable':bool(shutil.which('secret-tool'))}
    def require_key(self, tool):
        key=self.secret(tool)
        if not key:raise ValueError('Configure this connection before refreshing.')
        return key
    def openrouter(self):
        headers={'Authorization':'Bearer '+self.require_key('openrouter')}
        payload=mapping(self.get('https://openrouter.ai/api/v1/auth/key',headers)).get('data',{})
        if not isinstance(payload,dict):raise ValueError('Invalid usage response.')
        usage=payload.get('usage',0);limit=payload.get('limit')
        rows=[{'title':'Key','value':str(payload.get('label','OpenRouter'))}]
        for field,label in [('usage','Used'),('usage_daily','Today'),('usage_weekly','This week'),('usage_monthly','This month')]:
            if isinstance(payload.get(field),(int,float)):rows.append({'title':label,'value':'USD %.4f'%payload[field]})
        if isinstance(limit,(int,float)) and isinstance(usage,(int,float)):rows.append({'title':'Remaining limit','value':'USD %.4f'%max(0,limit-usage)})
        return {'title':'OpenRouter Usage','rows':rows,'note':'Read-only key usage. Your key is sent only to openrouter.ai.'}
    def plane(self):
        config=mapping(self.load().get('plane',{}))
        if not config.get('workspace'):raise ValueError('Configure your Plane workspace.')
        base=self.base_url(config.get('base','https://api.plane.so'));headers={'X-API-Key':self.require_key('plane')}
        me=mapping(self.get(base+'/api/v1/users/me/',headers));identifier=me.get('id')
        if not identifier:raise ValueError('Plane did not identify the account.')
        workspace=base+'/api/v1/workspaces/'+quote(config['workspace'],safe='')
        if config.get('project'):projects=[{'id':config['project'],'name':config['project']}]
        else:
            data=self.get(workspace+'/projects/?per_page=100',headers)
            projects=data.get('results',[]) if isinstance(data,dict) else data
            if not isinstance(projects,list):raise ValueError('Invalid project list.')
        items=[];partial=len(projects)>20
        for project in projects[:20]:
            project=mapping(project)
            if not project.get('id'):continue
            url=workspace+'/projects/'+quote(str(project['id']),safe='')+'/issues/?'+urlencode({'assignees':identifier,'per_page':100})
            data=self.get(url,headers);tasks=data.get('results',[]) if isinstance(data,dict) else data
            if not isinstance(tasks,list):raise ValueError('Plane returned an invalid task list.')
            if isinstance(data,dict) and data.get('next_page_results'):partial=True
            for task in tasks:
                task=mapping(task);task=dict(task,project_name=project.get('name',''),project_id=project['id']);items.append(task)
        items.sort(key=lambda i:str(i.get('updated_at','')),reverse=True)
        rows=[]
        for item in items:
            state=(item.get('state_detail') if isinstance(item.get('state_detail'),dict) else {}).get('name','')
            rows.append({'id':str(item.get('id','')),'title':str(item.get('name','Untitled task')),'value':str(state),'detail':str(item.get('project_name',''))+' · '+str(item.get('priority','')),'description':str(item.get('description_stripped',''))[:12000]})
        return {'title':'Plane Tasks','rows':rows,'note':'Assigned to your account, newest first. '+('Results are partial (20 projects / first 100 tasks per project).' if partial else 'Read-only; descriptions are plain text and never load remote content.')}
    def stocks(self):
        key=self.require_key('stocks');symbols=mapping(self.load().get('stocks',{})).get('symbols',['IBM']);rows=[]
        if not isinstance(symbols,list) or not 1<=len(symbols)<=5 or any(not isinstance(s,str) or not re.fullmatch(r'[A-Z0-9.:-]{1,25}',s) for s in symbols):raise ValueError('Invalid ticker configuration.')
        for symbol in symbols:
            payload=self.get('https://www.alphavantage.co/query?'+urlencode({'function':'GLOBAL_QUOTE','symbol':symbol,'apikey':key}))
            data=mapping(payload).get('Global Quote')
            if not isinstance(data,dict) or not data.get('05. price'):raise ValueError('Quote unavailable or provider rate limit reached. Try again later.')
            rows.append({'title':symbol,'value':str(data['05. price']),'detail':str(data.get('10. change percent',''))+' · '+str(data.get('07. latest trading day',''))})
        return {'title':'Watchlist','rows':rows,'note':'Provider quotes may be delayed. Prices use each instrument’s native currency; no trading actions are available.'}
    def sales(self):
        headers={'Authorization':'Bearer '+self.require_key('sales')};start=int(datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).timestamp());total={};cursor='';more=False
        for page in range(10):
            query={'created[gte]':start,'limit':100}
            if cursor:query['starting_after']=cursor
            result=mapping(self.get('https://api.stripe.com/v1/balance_transactions?'+urlencode(query),headers))
            if not isinstance(result.get('data'),list):raise ValueError('Stripe returned an invalid summary.')
            for item in result['data']:
                if not isinstance(item,dict):raise ValueError('Invalid transaction.')
                if item.get('type') not in ('charge','payment','refund','payment_refund'):continue
                currency=str(item.get('currency','')).upper();amount=item.get('amount')
                if isinstance(amount,int):total[currency]=total.get(currency,0)+amount
            more=bool(result.get('has_more'))
            if not more:break
            if not result['data']:raise ValueError('Stripe pagination was incomplete.')
            cursor=str(result['data'][-1]['id'])
        zero={'BIF','CLP','DJF','GNF','JPY','KMF','KRW','MGA','PYG','RWF','UGX','VND','VUV','XAF','XOF','XPF'}
        rows=[{'title':currency,'value':str(amount) if currency in zero else '%.2f'%(amount/100)} for currency,amount in sorted(total.items())]
        return {'title':'Sales today · Stripe','rows':rows,'note':'UTC day; charges minus refunds, grouped by currency. '+('Partial result: more than 1,000 transactions.' if more else 'Read-only; payouts and fees are not counted as sales.')}
    def ai_stats(self):
        rows=[];sessions=0;input_tokens=0;output_tokens=0;partial=False;deadline=time.monotonic()+3
        roots=[(Path.home()/'.codex/sessions','codex'),(Path.home()/'.claude/projects','claude')]
        for root,kind in roots:
            for path in root.rglob('*.jsonl') if root.exists() else []:
                if time.monotonic()>deadline:partial=True;break
                if path.is_symlink() or path.stat().st_size>20_000_000:continue
                sessions+=1;maximum_in=maximum_out=0;seen=set()
                try:
                    with path.open() as file:
                        for line in file:
                            if time.monotonic()>deadline:partial=True;break
                            if len(line)>2_000_000:continue
                            try:event=json.loads(line)
                            except ValueError:continue
                            if not isinstance(event,dict):continue
                            if kind=='codex':
                                payload=event.get('payload') or {};usage=(payload.get('info') or {}).get('total_token_usage') or {}
                                if payload.get('type')=='token_count':maximum_in=max(maximum_in,int(usage.get('input_tokens',0)));maximum_out=max(maximum_out,int(usage.get('output_tokens',0)))
                            else:
                                message=event.get('message') or {};usage=message.get('usage') or {};identifier=message.get('id')
                                if identifier and identifier not in seen:
                                    seen.add(identifier);maximum_in+=int(usage.get('input_tokens',0));maximum_out+=int(usage.get('output_tokens',0))
                except (OSError,ValueError,TypeError,AttributeError):continue
                input_tokens+=maximum_in;output_tokens+=maximum_out
        return {'title':'Local AI Stats','rows':[{'title':'Sessions scanned','value':str(sessions)},{'title':'Input tokens','value':str(input_tokens)},{'title':'Output tokens','value':str(output_tokens)}],'note':'Local Codex and Claude usage counters only; conversations are not saved or transmitted. '+('Scan time limit reached; totals are partial.' if partial else 'No estimated pricing or code-attribution claims.')}
    def licenses(self, event):
        data=self.load();items=data.get('keys',[]);action=event.get('action')
        if not isinstance(items,list) or any(not isinstance(i,dict) or not re.fullmatch('[a-f0-9]{32}',str(i.get('id',''))) or not isinstance(i.get('name'),str) for i in items):raise ValueError('Invalid license index.')
        if action=='saveLicense':
            name=str(event.get('name','')).strip();identifier=str(event.get('id') or __import__('uuid').uuid4().hex)
            if not name or len(name)>120 or not re.fullmatch('[a-f0-9]{32}',identifier):raise ValueError('Enter a license name.')
            value=str(event.get('credential','')).strip()
            if not value:raise ValueError('Enter the product key.')
            self.secret('license-'+identifier,value)
            items=[i for i in items if i.get('id')!=identifier]+[{'id':identifier,'name':name}];data['keys']=items;self.save(data)
        elif action in ('revealLicense','copyLicense','deleteLicense'):
            identifier=event.get('id');item=next((i for i in items if i.get('id')==identifier),None)
            if not item:raise ValueError('Choose a saved license.')
            if action=='revealLicense':return {'secret':self.secret('license-'+identifier),'id':identifier}
            if action=='copyLicense':
                binary=shutil.which('wl-copy')
                if not binary:raise ValueError('Wayland clipboard is unavailable.')
                result=subprocess.run([binary,'--paste-once'],input=self.secret('license-'+identifier),text=True,capture_output=True,timeout=5)
                if result.returncode:raise ValueError('Unable to copy this license.')
                return {'message':'Copied for one paste.'}
            self.secret('license-'+identifier,remove=True);data['keys']=[i for i in items if i.get('id')!=identifier];self.save(data);items=data['keys']
        return {'title':'License Keys','rows':[{'id':i['id'],'title':i['name'],'value':'••••••••'} for i in items],'note':'Product keys are stored in your login keyring; this file keeps only names and identifiers.'}
    def handle(self,event):
        event=mapping(event)
        tool=event.get('tool');action=event.get('action','query')
        if tool not in TOOLS:raise ValueError('Unknown shelf tool.')
        if tool=='aiStats' and action not in ('query',):raise ValueError('Local statistics have no credentials.')
        if action=='configuration':return self.configuration(tool)
        if tool=='keys':return self.licenses(event)
        if action=='configure':return self.configure(tool,event)
        if action!='query':raise ValueError('Unknown shelf action.')
        return getattr(self,'ai_stats' if tool=='aiStats' else tool)()

def main():
    try:
        raw=sys.stdin.readline(131073)
        if len(raw)>131072:raise ValueError('Request is too large.')
        print(json.dumps(DashboardTools().handle(json.loads(raw))))
    except (ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.SubprocessError):
        # Public, non-sensitive wording only; credentials never appear in logs.
        print(json.dumps({'error':'Unable to complete this request. Check the configuration, provider availability and unlocked login keyring.'}))

if __name__=='__main__':main()
