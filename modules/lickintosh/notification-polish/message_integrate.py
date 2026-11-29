from pathlib import Path

def update(root,source):
 root=Path(root);source=Path(source)
 for relative in ['rosa/overlays/cards','rosa/overlays']:
  (root/relative/'MessageSequence.js').write_text((source/'MessageSequence.js').read_text())
 p=root/'rosa/overlays/cards/NotifCard.qml';s=p.read_text();s='import "MessageSequence.js" as MessageSequence\n'+s
 a=s.index('        const m = card.msgs',s.index('    function syncChat()'));b=s.index('\n    }',a)
 s=s[:a]+'''        const next = MessageSequence.tail(card.msgs, card.notifBody);
        const current = [];
        for (let i=0;i<chatModel.count;i++)current.push(chatModel.get(i).t);
        if (MessageSequence.unchanged(current,next))return;
        chatModel.clear();
        for (const text of next)chatModel.append({t:text});'''+s[b:];p.write_text(s)
 p=root/'rosa/overlays/Island.qml';s=p.read_text();s='import "MessageSequence.js" as MessageSequence\n'+s
 s=s.replace('count = old.count + 1;\n            msgs = (old.msgs || [old.body]).concat([e.body]).slice(-3);','''const replacement = e.id !== undefined && old.id === e.id;
            count = old.count + (replacement ? 0 : 1);
            msgs = MessageSequence.merge(old.msgs || [old.body], e.body, replacement);''',1);p.write_text(s)
