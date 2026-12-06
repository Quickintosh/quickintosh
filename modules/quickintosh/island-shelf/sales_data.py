"""Read-only sales receipts with currency groups, refunds and UTC comparisons.
Provider transactions are normalized independently; no customer details are kept.
"""
from datetime import datetime,timezone,timedelta
from decimal import Decimal,InvalidOperation
from urllib.parse import urlencode
import re,time,os,fcntl

ZERO={'BIF','CLP','DJF','GNF','JPY','KMF','KRW','MGA','PYG','RWF','UGX','VND','VUV','XAF','XOF','XPF'}
THREE={'BHD','JOD','KWD','OMR','TND'}

def amount(value,currency,minor=True):
    try:n=Decimal(str(value))
    except InvalidOperation:raise ValueError('Invalid provider amount.') from None
    if not n.is_finite():raise ValueError('Invalid provider amount.')
    return n/(Decimal(10)**(0 if currency in ZERO else 3 if currency in THREE else 2)) if minor else n


def date(value):
    if isinstance(value,(int,float)):return datetime.fromtimestamp(value,timezone.utc)
    try:return datetime.fromisoformat(str(value).replace('Z','+00:00')).astimezone(timezone.utc)
    except (ValueError,TypeError,OverflowError):raise ValueError('Invalid provider timestamp.') from None


def transaction(identifier,stamp,currency,gross,fee=0,tax=None,provider='stripe',label='Sale',minor=True):
    currency=str(currency).upper()
    if not re.fullmatch('[A-Z]{3}',currency):raise ValueError('Invalid provider currency.')
    if not identifier:raise ValueError('Provider transaction ID is missing.')
    moment=date(stamp)
    return dict(id=provider+':'+str(identifier),created=moment.timestamp(),currency=currency,gross=amount(gross,currency,minor),fee=amount(fee,currency,minor),tax=None if tax is None else amount(tax,currency,minor),provider=provider,label=str(label)[:100])


def stripe(client,key,since,until):
    result=[];cursor='';partial=False
    for page in range(10):
        params={'created[gte]':int(since.timestamp()),'created[lt]':int(until.timestamp())+1,'limit':100}
        if cursor:params['starting_after']=cursor
        response=client.get('https://api.stripe.com/v1/balance_transactions?'+urlencode(params),{'Authorization':'Bearer '+key})
        items=response.get('data')
        if not isinstance(items,list):raise ValueError('Invalid Stripe response.')
        for item in items:
            if not isinstance(item,dict):raise ValueError('Invalid Stripe transaction.')
            if item.get('type') not in ('charge','payment','refund','payment_refund'):continue
            result.append(transaction(item.get('id',''),item.get('created'),item.get('currency'),item.get('amount'),item.get('fee',0),provider='stripe',label='Refund' if 'refund' in item.get('type','') else 'Sale'))
        if not response.get('has_more'):break
        if not items or not items[-1].get('id'):raise ValueError('Incomplete Stripe pagination.')
        cursor=items[-1]['id']
    else:partial=True
    return result,partial,['Stripe balance entries do not expose sale tax; tax is retained.']


def polar(client,key,since,until):
    headers={'Authorization':'Bearer '+key};result=[];partial=False
    for page in range(1,11):
        params={'created_after':since.isoformat(),'created_before':until.isoformat(),'limit':100,'page':page,'sorting':'-created_at'}
        data=client.get('https://api.polar.sh/v1/orders/?'+urlencode(params),headers);items=data.get('items')
        if not isinstance(items,list):raise ValueError('Invalid Polar orders.')
        for order in items:
            if not isinstance(order,dict):raise ValueError('Invalid Polar order.')
            if not order.get('paid') and order.get('status') not in ('paid','refunded','partially_refunded'):continue
            currency=str(order.get('currency','')).upper();fee=order.get('platform_fee_amount',0) if str(order.get('platform_fee_currency') or currency).upper()==currency else 0
            result.append(transaction(order['id'],order['created_at'],currency,order['total_amount'],fee,order.get('tax_amount',0),'polar',str(order.get('description') or 'Order')))
        pages=(data.get('pagination') or {}).get('max_page',1)
        if page>=pages:break
    else:partial=True
    for page in range(1,11):
        data=client.get('https://api.polar.sh/v1/refunds/?'+urlencode({'limit':100,'page':page,'sorting':'-created_at','succeeded':'true'}),headers);items=data.get('items')
        if not isinstance(items,list):raise ValueError('Invalid Polar refunds.')
        older=False
        for refund in items:
            moment=date(refund['created_at'])
            if moment<since:older=True;continue
            if moment>=until or refund.get('status')!='succeeded':continue
            tax=refund.get('tax_amount',0);result.append(transaction('refund-'+refund['id'],moment.timestamp(),refund['currency'],-(refund['amount']+tax),0,-tax,'polar','Refund'))
        if older or page>=(data.get('pagination') or {}).get('max_page',1):break
    else:partial=True
    return result,partial,[]


def lemon(client,key,since,until):
    headers={'Authorization':'Bearer '+key,'Accept':'application/vnd.api+json'};result=[];partial=False;warnings=['Lemon Squeezy does not expose per-order processing fees; those fees are retained.']
    for page in range(1,11):
        data=client.get('https://api.lemonsqueezy.com/v1/orders?'+urlencode({'page[number]':page,'page[size]':100,'sort':'-created_at'}),headers)
        items=data.get('data')
        if not isinstance(items,list):raise ValueError('Invalid Lemon Squeezy orders.')
        for order in items:
            values=order['attributes'];created=date(values['created_at']);currency=values['currency'];gross=values['total'];tax=values.get('tax',0)
            if values.get('test_mode') or values.get('status') not in ('paid','refunded','partial_refund'):continue
            title=(values.get('first_order_item') or {}).get('product_name','Order')
            if since<=created<until:result.append(transaction(order['id'],created.timestamp(),currency,gross,0,tax,'lemon',title))
            refunded=values.get('refunded_amount',gross if values.get('refunded') else 0)
            if refunded:
                if values.get('refunded_at'):
                    stamp=date(values['refunded_at'])
                    if since<=stamp<until:result.append(transaction('refund-'+str(order['id']),stamp.timestamp(),currency,-refunded,0,None,'lemon','Refund'))
                else:
                    partial=True
                    if 'Refund timing unavailable for some Lemon Squeezy orders.' not in warnings:warnings.append('Refund timing unavailable for some Lemon Squeezy orders.')
        last=(data.get('meta') or {}).get('page',{}).get('lastPage',1)
        if page>=last:break
    else:partial=True
    return result,partial,warnings


def query(client):
    client.root.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd=os.open(client.root/'.sales.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'r+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return _query(client)


def _query(client):
    config=client.load().get('sales',{});providers=config.get('providers',['stripe']);now=datetime.now(timezone.utc);today=now.replace(hour=0,minute=0,second=0,microsecond=0);yesterday=today-timedelta(days=1)
    rows=[];warnings=[];partial=False;transactions=[];successful=[]
    for provider in providers:
        if provider not in ('stripe','polar','lemon'):raise ValueError('Unknown sales provider.')
        try:
            key=client.require_key('sales' if provider=='stripe' else 'sales-'+provider)
            events,incomplete,notes=globals()[provider](client,key,yesterday,now);transactions.extend(events);partial|=incomplete;warnings.extend(notes);successful.append(provider)
        except (ValueError,KeyError,TypeError,AttributeError,OverflowError):warnings.append(provider.title()+' unavailable; its sales are excluded.');partial=True
    if not successful:raise ValueError('No sales provider is available.')
    # Provider IDs prevent double-counting at page boundaries.
    transactions=list({item['id']:item for item in transactions if yesterday.timestamp()<=item['created']<now.timestamp()}.values())
    if config.get('convertCurrency'):
        target=config.get('currency','USD');sources=sorted({item['currency'] for item in transactions if item['currency']!=target})
        if sources:
            try:
                cache=client.load().get('salesRates',{})
                if cache.get('base')==target and set(sources)<=set(cache.get('rates',{})) and time.time()-cache.get('fetchedAt',0)<3600:
                    rates={code:Decimal(value) for code,value in cache['rates'].items()};rate_dates=cache.get('dates',[])
                else:
                    response=client.get('https://api.frankfurter.dev/v2/rates?'+urlencode({'base':target,'quotes':','.join(sources)}))
                    if not isinstance(response,list):raise ValueError('Invalid exchange rates.')
                    rates={};rate_dates=[]
                    for row in response:
                        if row.get('base')!=target or row.get('quote') not in sources:continue
                        rate=amount(row['rate'],target,False)
                        if rate<=0:raise ValueError('Invalid exchange rate.')
                        rates[row['quote']]=rate;rate_dates.append(str(row.get('date','')))
                    client.mutate(lambda data:data.update(salesRates={'base':target,'rates':{k:str(v) for k,v in rates.items()},'dates':sorted(set(rate_dates)),'fetchedAt':time.time()}))
                for item in transactions:
                    currency=item['currency']
                    if currency in rates:
                        for field in ['gross','fee','tax']:
                            if item[field] is not None:item[field]/=rates[currency]
                        item['currency']=target
                missing=set(sources)-set(rates)
                if missing:partial=True;warnings.append('No conversion rate for '+', '.join(sorted(missing))+'; these amounts remain separate.')
                warnings.append('Estimated conversion using Frankfurter reference rates: '+', '.join(sorted(set(rate_dates)))+'. Actual settlement rates may differ.')
            except (ValueError,KeyError,TypeError,AttributeError,InvalidOperation):
                partial=True;warnings.append('Conversion unavailable; original currencies remain separate.')
    exclude_fees=config.get('excludeFees') is True;exclude_tax=config.get('excludeTax') is True
    def net(item):return item['gross']-(item['fee'] if exclude_fees else 0)-(item['tax'] if exclude_tax and item['tax'] is not None else 0)
    currencies=sorted({item['currency'] for item in transactions});summaries=[];provider_rows=[];charts=[]
    elapsed=(now-today).total_seconds()
    for currency in currencies:
        events=[item for item in transactions if item['currency']==currency];current=sum((net(item) for item in events if item['created']>=today.timestamp()),Decimal(0));prior=sum((net(item) for item in events if yesterday.timestamp()<=item['created']<yesterday.timestamp()+elapsed),Decimal(0))
        delta=(current-prior)*100/abs(prior) if prior else None
        summaries.append({'title':currency,'value':format(current,'f'),'detail':'Yesterday at this time: '+format(prior,'f')+(' · %+.1f%%'%delta if delta is not None else ''),'amount':format(current,'f')})
        for provider in successful:
            total=sum((net(item) for item in events if item['provider']==provider and item['created']>=today.timestamp()),Decimal(0));provider_rows.append({'title':provider.title(),'value':currency+' '+format(total,'f')})
        series_today=[];series_yesterday=[]
        for hour in range(25):
            series_today.append(float(sum((net(item) for item in events if today.timestamp()<=item['created']<today.timestamp()+min(hour*3600,elapsed)),Decimal(0))))
            series_yesterday.append(float(sum((net(item) for item in events if yesterday.timestamp()<=item['created']<yesterday.timestamp()+hour*3600),Decimal(0))))
        charts.append({'currency':currency,'today':series_today,'yesterday':series_yesterday,'elapsedHours':elapsed/3600})
    goal_currency=config.get('currency','USD');goal=amount(config.get('goal','0'),goal_currency,False);total=next((Decimal(row['amount']) for row in summaries if row['title']==goal_currency),Decimal(0))
    def record(data):
        state=data.get('salesState',{});day=today.date().isoformat();ids={item['id'] for item in transactions if item['created']>=today.timestamp() and item['gross']>0};new=ids-set(state.get('seen',[])) if state.get('day')==day and state.get('providers')==sorted(successful) and not partial and not state.get('partial') else set()
        data['salesState']={'day':day,'seen':sorted(ids),'partial':partial,'providers':sorted(successful)};return new
    new=client.mutate(record);activities=[]
    for item in transactions:
        if item['id'] in new and not config.get('hideAmounts'):
            activities.append({'id':'sale-event-'+item['id'],'kind':'sales','title':'New sale · '+item['provider'].title(),'value':item['currency']+' '+format(net(item),'f'),'subtitle':'Sales today','color':'#30d158','ttl':8})
    orders=[dict(id=item['id'],title=item['label'],value=item['currency']+' '+format(net(item),'f'),detail=item['provider'].title()+' · '+datetime.fromtimestamp(item['created'],timezone.utc).strftime('%H:%M UTC')) for item in sorted(transactions,key=lambda i:i['created'],reverse=True) if item['created']>=today.timestamp()]
    ticker_amount=next((row['value'] for row in summaries if row['title']==goal_currency),'0')
    if config.get('monitor') and not config.get('hideAmounts') and goal_currency in {row['title'] for row in summaries}:activities.append({'id':'sales-ticker','kind':'sales','title':'Sales today','value':goal_currency+' '+ticker_amount,'subtitle':'Today · UTC','color':'#30d158','ttl':min(3600,max(120,config.get('refreshSeconds',300) or 300)*2)})
    else:activities.append({'id':'sales-ticker','remove':True})
    if config.get('hideAmounts'):
        for row in summaries+provider_rows+orders:row['value']='••••';row.pop('amount',None);row['detail']='Amounts hidden'
        charts=[]
    return {'title':'Sales today','monitoring':config.get('monitor') is True,'hideAmounts':config.get('hideAmounts') is True,'hideWhileSharing':config.get('hideWhileSharing',True) is not False,'rows':summaries,'providers':provider_rows,'orders':orders[:100],'charts':charts,'activities':activities,'goal':None if config.get('hideAmounts') or goal<=0 else {'currency':goal_currency,'target':format(goal,'f'),'amount':format(total,'f'),'progress':float(max(0,min(1,total/goal)))},'partial':partial,'note':'UTC day. Refunds are negative. '+('Fees deducted. ' if exclude_fees else 'Fees retained. ')+('Known tax deducted; missing tax retained. ' if exclude_tax else 'Tax retained. ')+' '.join(warnings)+(' Partial provider/pagination result.' if partial else '')}
