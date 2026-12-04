import json,os,sys
from pathlib import Path
from history import History
state=Path(os.environ['QUICKINTOSH_INTELLIGENCE_STATE']);request=json.load(sys.stdin);history=History(state/'conversations.sqlite');action=request.get('action','list');data=request.get('data',{})
try:
 if action=='list':result={'chats':history.list(**{k:v for k,v in data.items() if k in ('search','archived','limit','offset')})}
 elif action=='create':
  result={'id':history.create(data.get('title','New conversation'),data.get('workspace',''))};active=state/'active-chat.json';active.write_text(json.dumps(result));active.chmod(0o600)
 elif action=='messages':result={'messages':history.messages(data['id'],data.get('limit',100),data.get('before'))}
 elif action=='append':result={'id':history.append(data['id'],data['role'],data['text'],data.get('turnId'))}
 elif action=='update':history.update(data.pop('id'),**data);result={}
 elif action=='delete':history.delete(data['id']);result={}
 elif action=='clear':history.clear();result={}
 elif action=='export':result=history.export(data['id'])
 elif action=='active':
  active=state/'active-chat.json'
  try:result=json.loads(active.read_text());history.db.execute('SELECT id FROM chats WHERE id=?',(result['id'],)).fetchone() or (_ for _ in ()).throw(ValueError('Missing conversation'))
  except (OSError,ValueError,KeyError):result={'id':history.create()};active.write_text(json.dumps(result));active.chmod(0o600)
  if 'select' in data:
   assert history.db.execute('SELECT id FROM chats WHERE id=?',(data['select'],)).fetchone();result={'id':data['select']};active.write_text(json.dumps(result));active.chmod(0o600)
  workspace=data.get('workspace','')
  if workspace:
   prior=history.db.execute('SELECT workspace FROM chats WHERE id=?',(result['id'],)).fetchone()
   if prior and prior[0]!=workspace:
    result={'id':history.create(workspace=workspace)};active.write_text(json.dumps(result));active.chmod(0o600)
  row=history.db.execute('SELECT conversation_id,thread_id,title,parent_message_id FROM chats WHERE id=?',(result['id'],)).fetchone();result.update(dict(zip(['conversationId','threadId','title','parentMessageId'],row)))
 else:raise ValueError('Unknown history action')
 print(json.dumps(result,ensure_ascii=False))
finally:history.close()
