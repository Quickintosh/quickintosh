#!/usr/bin/env python3
from pathlib import Path
from showcase_content import COPY
root=Path(__file__).resolve().parents[2]
for lang,t in COPY.items():
 prefix='../../website/assets/';site='https://anglesofsin.github.io/quickintosh/'+lang+'.html'
 md=f'<p align="center"><img src="{prefix}quickintosh.png" width="160" alt="Quickintosh"></p>\n<h1 align="center">Quickintosh</h1>\n<p align="center">'+t['headline'].replace('\n',' ')+'</p>\n\n[Português](pt.md) · [English](en.md) · [Español](es.md)\n\n'+t['intro']+'\n\n## '+t['explore']+'\n\n[![Quickintosh]('+prefix+'widget-editor.gif)]('+site+')\n\n['+t['watch']+']('+site+')\n\n'
 for title,text,asset in [(t['island'],t['islandText'],'music-expanded'),(t['files'],t['filesText'],'file-tray'),(t['glass'],t['glassText'],'control-glass'),(t['lock'],t['lockText'],'lock-screen'),(t['personal'],t['personalText'],'settings')]:
  md+='## '+title+'\n\n'+text+'\n\n[!['+title+']('+prefix+asset+('.gif' if asset in ['music-expanded','control-glass'] else '.webp')+')]('+site+')\n\n'
 md+='## '+t['install']+'\n\n'+t['installText']+'\n\n- [NixOS](../REPRODUCING.md)\n- [Arch](../ARCH.md)\n- ['+t['releases']+'](https://github.com/anglesofsin/quickintosh/releases)\n\n'+t['capture']+'\n\n[Media](MEDIA.md) · [Validation](VALIDATION.md) · [Capture sources](PRODUCTION.md) · [Keyboard shortcuts](SHORTCUTS.md)\n'
 (root/'docs/presentation'/f'{lang}.md').write_text(md)
md=(root/'docs/presentation/en.md').read_text().replace('../../website/','website/').replace('(pt.md)','(docs/presentation/pt.md)').replace('(en.md)','(docs/presentation/en.md)').replace('(es.md)','(docs/presentation/es.md)').replace('(../','(docs/');
for file in ['MEDIA','VALIDATION','PRODUCTION','SHORTCUTS']:md=md.replace('('+file+'.md)','(docs/presentation/'+file+'.md)')
(root/'README.md').write_text(md)
