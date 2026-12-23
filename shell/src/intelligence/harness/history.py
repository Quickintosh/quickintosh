"""Private, indexed conversation storage. Context is paged, never all loaded."""
import json,os,sqlite3,time,uuid
from pathlib import Path
class History:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db=sqlite3.connect(self.path);os.chmod(self.path,0o600)
        self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY,title TEXT NOT NULL,created REAL,updated REAL,archived INTEGER DEFAULT 0,thread_id TEXT,conversation_id TEXT,workspace TEXT,summary TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,chat_id TEXT REFERENCES chats(id) ON DELETE CASCADE,role TEXT,text TEXT,created REAL,turn_id TEXT);
CREATE INDEX IF NOT EXISTS message_chat ON messages(chat_id,created);CREATE UNIQUE INDEX IF NOT EXISTS message_turn ON messages(chat_id,turn_id,role) WHERE turn_id IS NOT NULL;''')
        if 'parent_message_id' not in [row[1] for row in self.db.execute('PRAGMA table_info(chats)')]:self.db.execute('ALTER TABLE chats ADD COLUMN parent_message_id TEXT');self.db.commit()
    def create(self,title='New conversation',workspace=''):
        ident=str(uuid.uuid4());now=time.time();self.db.execute('INSERT INTO chats(id,title,created,updated,workspace) VALUES(?,?,?,?,?)',(ident,title[:180],now,now,workspace));self.db.commit();return ident
    def list(self,search='',archived=False,limit=50,offset=0):
        self.db.row_factory=sqlite3.Row
        return [dict(r) for r in self.db.execute('SELECT id,title,created,updated,archived,workspace,thread_id,conversation_id FROM chats WHERE archived=? AND (title LIKE ? OR id IN (SELECT chat_id FROM messages WHERE text LIKE ?)) ORDER BY updated DESC LIMIT ? OFFSET ?',(int(archived),'%'+search[:200]+'%','%'+search[:200]+'%',min(100,max(1,int(limit))),max(0,int(offset))))]
    def messages(self,chat,limit=100,before=None):
        self.db.row_factory=sqlite3.Row
        rows=self.db.execute('SELECT id,role,text,created,turn_id FROM messages WHERE chat_id=? AND created<? ORDER BY created DESC LIMIT ?',(chat,float(before or time.time()+1),min(200,max(1,int(limit))))).fetchall()
        return [dict(r) for r in reversed(rows)]
    def append(self,chat,role,text,turn_id=None):
        if role not in ('user','assistant','tool','system'):raise ValueError('Invalid message role')
        if not isinstance(text,str) or len(text)>200000:raise ValueError('Message too large')
        now=time.time();ident=str(uuid.uuid4());self.db.execute('INSERT OR IGNORE INTO messages VALUES(?,?,?,?,?,?)',(ident,chat,role,text,now,turn_id));
        if turn_id:self.db.execute('UPDATE messages SET text=? WHERE chat_id=? AND turn_id=? AND role=?',(text,chat,turn_id,role))
        self.db.execute("UPDATE chats SET updated=?,title=CASE WHEN title='New conversation' AND ?='user' THEN ? ELSE title END WHERE id=?",(now,role,text[:80].replace('\n',' '),chat));self.db.commit();return ident
    def update(self,chat,**values):
        for key,value in values.items():
            if key not in ('title','archived','thread_id','conversation_id','parent_message_id','summary'):raise ValueError('Invalid chat field')
            if key=='archived':value=int(bool(value))
            else:value=str(value)[:(24000 if key=='summary' else 180)]
            self.db.execute('UPDATE chats SET '+key+'=? WHERE id=?',(value,chat))
        self.db.commit()
    def delete(self,chat):self.db.execute('DELETE FROM chats WHERE id=?',(chat,));self.db.commit()
    def clear(self):self.db.execute('DELETE FROM chats');self.db.commit();self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)');self.db.execute('VACUUM')
    def export(self,chat):
        self.db.row_factory=sqlite3.Row;row=self.db.execute('SELECT * FROM chats WHERE id=?',(chat,)).fetchone()
        if not row:raise ValueError('Conversation not found')
        return {'version':1,'chat':dict(row),'messages':[dict(r) for r in self.db.execute('SELECT role,text,created FROM messages WHERE chat_id=? ORDER BY created',(chat,))]}
    def close(self):self.db.close()
