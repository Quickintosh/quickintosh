"""Read windows, monitors and focus over the compositor socket instead of a new process per read."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent


def write(name, text):
    path = root/name
    if path.exists():
        path.chmod(path.stat().st_mode | 0o200)
    path.write_text(text)


def block(text, start):
    """End of the braces that open at or after start."""
    depth = 0
    for i in range(text.index('{',start),len(text)):
        depth += {'{':1,'}':-1}.get(text[i],0)
        if not depth:
            return i+1
    raise AssertionError('Unbalanced braces')


def convert(name, identity, queries, hidden=False):
    text = (root/name).read_text()
    assert text.count(identity) == 1,(name,identity)
    start = text.rindex('Process',0,text.index(identity))
    end = block(text,start)
    old = text[start:end]
    assert old.count('Process') == 1 and old.count('StdioCollector') == 1,(name,old)
    collector = old.index('stdout')
    collector_end = block(old,collector)
    collected = old[collector:collector_end]
    if 'onStreamFinished' in collected:
        body = collected.index('onStreamFinished')
        handler = collected[collected.index('{',body):block(collected,body)].replace('this.text','text')
        new = old[:collector]+'onFinished:text=>'+handler+old[collector_end:]
    else:
        # The result was read on exit, from a named collector.
        output = collected.split('id:')[1].split()[0]
        assert old.count('onExited:') == 1 and old.count(output+'.text') == 1,(name,old)
        new = old[:collector]+old[collector_end:].lstrip().replace('onExited:','onFinished: text =>').replace(output+'.text','text')
    following = new[new.index(identity)+len(identity)]
    separator = ';' if following == ';' else '\n        '
    extra = separator+'queries: '+queries+(separator+'hiddenWindows: true' if hidden else '')
    new = new.replace('Process','CompositorQuery',1).replace(identity,identity+extra,1)
    assert 'command:' in new
    write(name,text[:start]+new+text[end:])


write('services/CompositorQuery.qml',(here/'CompositorQuery.qml').read_text())
write('services/qmldir',(root/'services/qmldir').read_text().rstrip()+'\nCompositorQuery CompositorQuery.qml\n')
convert('components/glass/GlassTracker.qml','id:clientsQuery','["clients"]')
convert('components/glass/GlassTracker.qml','id: monitorQuery','["monitors"]')
convert('ui/topbar/menubar/globalmenu/GlobalMenuService.qml','id:focusQuery','["activewindow"]')
convert('ui/dock/Dock.qml','id: _hyprClients','["clients"]',hidden=True)
convert('ui/dock/Dock.qml','id: _hyprActive','["activewindow"]')
