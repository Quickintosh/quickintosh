"""Local usage receipts. Persist/transmit no message text; count metadata only."""
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import json
import time


def timestamp(value):
    try:
        parsed=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        return parsed.astimezone()
    except (ValueError,TypeError,OverflowError):return None


def number(value):
    return max(0,value) if isinstance(value,int) and not isinstance(value,bool) else 0


def scan(home=None,scope='all',seconds=3):
    home=Path(home or Path.home());now=datetime.now().astimezone();deadline=time.monotonic()+seconds
    scope=scope if scope in ('all','today','week','month') else 'all'
    start={'today':now.date(),'week':(now-timedelta(days=now.weekday())).date(),'month':now.date().replace(day=1)}.get(scope)
    days=defaultdict(lambda:dict(input=0,output=0,userWords=0,assistantWords=0,events=0,activeSeconds=0))
    hours=defaultdict(int);sessions=0;input_total=output_total=0;partial=False;longest=0;undated=0;files=0
    for root,kind in [(home/'.codex/sessions','codex'),(home/'.claude/projects','claude')]:
        for path in root.rglob('*.jsonl') if root.exists() else []:
            if time.monotonic()>deadline or files>=1000:partial=True;break
            files+=1
            try:
                if path.is_symlink() or path.stat().st_size>20_000_000:partial=True;continue
                previous_in=previous_out=0;seen={};words_seen={};first=last=None;session_used=False;session_undated=False
                with path.open() as stream:
                    for line_index,line in enumerate(stream):
                        if time.monotonic()>deadline:partial=True;break
                        if len(line)>2_000_000:partial=True;continue
                        try:event=json.loads(line)
                        except ValueError:continue
                        if not isinstance(event,dict):continue
                        moment=timestamp(event.get('timestamp'));date=moment.date() if moment else None
                        included=not start or (date is not None and date>=start)
                        if moment:
                            if first is None:first=moment
                            if included:
                                day=days[date.isoformat()];day['events']+=1;hours[moment.hour]+=1
                                if last and last.date()==date:
                                    gap=(moment-last).total_seconds()
                                    if 0<gap<=300:day['activeSeconds']+=gap
                            last=moment
                        delta_in=delta_out=0;text='';role='';word_identifier=event.get('id') or event.get('timestamp') or line_index
                        if kind=='codex':
                            payload=event.get('payload')
                            if not isinstance(payload,dict):continue
                            info=payload.get('info') or {};usage=info.get('total_token_usage') if isinstance(info,dict) else None
                            if payload.get('type')=='token_count' and isinstance(usage,dict):
                                current_in=number(usage.get('input_tokens'));current_out=number(usage.get('output_tokens'))
                                delta_in=current_in-previous_in if current_in>=previous_in else current_in
                                delta_out=current_out-previous_out if current_out>=previous_out else current_out
                                previous_in=current_in;previous_out=current_out
                            if event.get('type')=='event_msg' and payload.get('type') in ('agent_message','user_message'):
                                role='assistant' if payload['type']=='agent_message' else 'user';text=payload.get('message','');word_identifier=payload.get('id') or word_identifier
                        else:
                            message=event.get('message')
                            if not isinstance(message,dict):continue
                            usage=message.get('usage') or {};identifier=message.get('id');word_identifier=identifier or word_identifier;role=message.get('role',event.get('type',''))
                            if identifier and isinstance(usage,dict):
                                current=(number(usage.get('input_tokens')),number(usage.get('output_tokens')));old=seen.get(identifier,(0,0))
                                delta_in=max(0,current[0]-old[0]);delta_out=max(0,current[1]-old[1]);seen[identifier]=(max(old[0],current[0]),max(old[1],current[1]))
                            content=message.get('content','')
                            text=content if isinstance(content,str) else ' '.join(block.get('text','') for block in content if isinstance(block,dict) and isinstance(block.get('text'),str)) if isinstance(content,list) else ''
                        if not included:continue
                        session_used=True;input_total+=delta_in;output_total+=delta_out
                        if date:
                            day=days[date.isoformat()];day['input']+=delta_in;day['output']+=delta_out
                            if isinstance(text,str) and role in ('user','assistant'):
                                fingerprint=hashlib.sha256((role+'\0'+str(word_identifier)).encode()).digest()
                                count=len(text.split());previous=words_seen.get(fingerprint,0)
                                day[role+'Words']+=max(0,count-previous);words_seen[fingerprint]=max(previous,count)
                        elif delta_in or delta_out:session_undated=True
                if session_used:sessions+=1
                if session_undated:undated+=1
                if first and last:longest=max(longest,max(0,(last-first).total_seconds()))
            except (OSError,ValueError,TypeError,OverflowError):partial=True;continue
    active=sum(d['activeSeconds'] for d in days.values());user_words=sum(d['userWords'] for d in days.values());assistant_words=sum(d['assistantWords'] for d in days.values())
    rows=[{'title':'Sessions scanned','value':str(sessions)},{'title':'Input tokens','value':str(input_total)},{'title':'Output tokens','value':str(output_total)},
          {'title':'Active event time','value':'%dh %02dm'%(int(active//3600),int(active%3600//60))},
          {'title':'Your words','value':str(user_words)},{'title':'Assistant words','value':str(assistant_words)}]
    if hours:rows.append({'title':'Busiest local hour','value':'%02d:00'%max(hours,key=hours.get)})
    if days:rows.append({'title':'Busiest day','value':max(days,key=lambda day:days[day]['events'])})
    if longest and scope=='all':rows.append({'title':'Longest observed session span','value':'%.1f h'%(longest/3600)})
    note='Local counters only; no conversation text is saved or transmitted. Active time sums gaps of up to five minutes between events. '
    if undated:note+='Undated usage is included only in all-time totals. '
    if partial:note+='Scan limit reached; this receipt is partial. '
    note+='Costs and AI code attribution are not inferred from token counts.'
    return {'title':'Local AI Stats','scope':scope,'rows':rows,'days':[dict(date=date,**value) for date,value in sorted(days.items())],
            'receipt':{'activeSeconds':round(active),'inputTokens':input_total,'outputTokens':output_total,'userWords':user_words,'assistantWords':assistant_words,'sessions':sessions,'partial':partial},'note':note}
