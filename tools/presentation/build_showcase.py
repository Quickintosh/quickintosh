#!/usr/bin/env python3
from pathlib import Path
from html import escape as esc
from showcase_content import COPY
root=Path(__file__).resolve().parents[2];web=root/'website';names={'pt':'Português','en':'English','es':'Español'};remote='https://github.com/anglesofsin/quickintosh'
def media(key,t,full=False):
 base='assets/'+key;isold=key in ['quick-look','floating-player','settings'];video='assets/quick-look-demo.mp4' if key=='quick-look' else None if isold or key=='lock-screen' or key.startswith('settings-') or key in ['spotlight','applications','desktop-widgets','notification-center'] else base+'.mp4'
 label=t['labels'].get(key,key)
 if not video:return f'<figure class="still"><a href="{base}.webp"><img src="{base}.webp" loading="lazy" alt="{esc(label)}" width="1920" height="1080"></a></figure>'
 return f'''<div class="demo" data-demo><video muted loop playsinline preload="none" poster="{base}.webp" aria-label="{esc(label)}"><source src="{video}" type="video/mp4"></video><div class="demo-controls"><button data-play aria-label="{t['pause']}">{t['pause']}</button><input data-seek type="range" min="0" max="100" value="0" step="0.1" aria-label="{esc(label)}"><button data-replay>{t['replay']}</button><button data-full>{t['full']}</button></div><p class="media-error" hidden>{t['fallback']} <a href="{base}.webp">{t['more']}</a></p></div>'''
def section(id,title,desc,keys,t):
 tabs=''.join(f'<button role="tab" id="{id}-tab-{i}" aria-controls="{id}-panel-{i}" aria-selected="{str(i==0).lower()}" tabindex="{0 if i==0 else -1}" data-tab="{i}">{t["labels"][k]}</button>' for i,k in enumerate(keys))
 panels=''.join(f'<div role="tabpanel" id="{id}-panel-{i}" aria-labelledby="{id}-tab-{i}" {"hidden" if i else ""}>{media(k,t)}</div>' for i,k in enumerate(keys))
 return f'<section id="{id}" class="feature-section"><div class="section-copy"><h2>{title}</h2><p>{desc}</p></div><div data-tabs><div class="tab-list" role="tablist" aria-label="{title}">{tabs}</div><div class="stage">{panels}</div></div></section>'
for lang,t in COPY.items():
 nav=''.join(f'<a href="{k}.html" lang="{k}" {"aria-current=page" if lang==k else ""}>{v}</a>' for k,v in names.items())
 body=f'''<header class="site-header"><a class="wordmark" href="#"><img src="assets/quickintosh.png" width="32" height="32" alt="">Quickintosh</a><nav>{nav}</nav><button id="motion" aria-pressed="false">{t['motion']}</button><a class="small-button" href="#install">{t['releases']}</a></header><main id="main"><section class="hero"><img class="logo" src="assets/quickintosh.png" width="160" height="160" alt="Quickintosh"><h1>{esc(t['headline']).replace(chr(10),'<br>')}</h1><p>{t['intro']}</p><a class="primary" href="#island">{t['explore']} <span aria-hidden="true">↗</span></a><div class="hero-film">{media('desktop-light',t,True)}</div><p class="proof-note">{t['capture']}</p></section>'''
 body+=section('island',t['island'],t['islandText'],['music-expanded','widget-editor','widget-catalog','weather','focus','notes','audio','clipboard'],t)
 body+=section('states',t['statesTitle'],t['statesText'],['state-power','state-timer','state-focus','state-volume','state-download','state-download-done','state-bt','state-vpn','state-notif','state-music'],t)
 body+=section('files',t['files'],t['filesText'],['file-tray','drop-actions','transform','quick-look'],t)
 body+=section('glass',t['glass'],t['glassText'],['control-glass','control-dark','notifications'],t)
 body+=section('desktop',t['desktopTitle'],t['desktopText'],['spotlight','applications','desktop-widgets','notification-center'],t)
 body+=f'<section class="feature-section" id="lock"><div class="section-copy"><h2>{t["lock"]}</h2><p>{t["lockText"]}</p></div>{media("lock-screen",t)}</section>'
 body+=section('personal',t['personal'],t['personalText'],['desktop-light','desktop-dark','settings','settings-wallpaper','settings-dock','settings-island','settings-controls','floating-player'],t)
 cards=[]
 for cat,keys in enumerate([['music-expanded','widget-editor','widget-catalog','weather','focus','notes','audio','clipboard','notifications'],['file-tray','drop-actions','transform','quick-look'],['control-glass','lock-screen','floating-player','spotlight','applications','desktop-widgets','notification-center'],['settings','desktop-light','desktop-dark']]):
  for key in keys:cards.append(f'<a class="explore-item" data-category="{cat}" data-title="{esc(t["labels"][key].lower())}" href="assets/{key}.webp"><img src="assets/{key}.webp" loading="lazy" alt="" width="320" height="180"><span>{t["labels"][key]}</span><span aria-hidden="true">↗</span></a>')
 filters=f'<button data-filter="all" aria-pressed="true">{t["allcat"]}</button>'+''.join(f'<button data-filter="{i}" aria-pressed="false">{v}</button>' for i,v in enumerate(t['categories']))
 body+=f'''<section id="explore"><div class="section-copy"><h2>{t['all']}</h2><p>{t['allText']}</p></div><div class="explore-tools"><div class="filters">{filters}</div><input type="search" id="feature-search" placeholder="{t['search']}" aria-label="{t['search']}"></div><div class="explore-grid">{''.join(cards)}</div></section><section id="install"><img src="assets/quickintosh.png" alt="" width="100" height="100"><h2>{t['install']}</h2><p>{t['installText']}</p><div class="actions"><a class="primary" href="{remote}/releases">{t['releases']}</a><a href="{remote}/blob/main/docs/REPRODUCING.md">{t['docs']} ↗</a><a href="{remote}">GitHub ↗</a></div></section></main><footer><a class="wordmark" href="#">Quickintosh</a><p>{t['capture']}</p><a href="{remote}/blob/main/docs/presentation/VALIDATION.md">{t['docs']}</a><span>Linux · Independent project</span></footer>'''
 config={k:t[k] for k in ['motion','resume','play','pause']}
 page=f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{esc(t["intro"])}"><meta name="theme-color" content="#f5f6f8"><title>Quickintosh — {t["watch"]}</title><link rel="icon" href="assets/quickintosh.png"><link rel="stylesheet" href="showcase.css"><script id="ui-copy" type="application/json">{__import__("json").dumps(config,ensure_ascii=False)}</script><script defer src="showcase.js"></script></head><body><a class="skip" href="#main">{t["explore"]}</a>{body}</body></html>'
 (web/(lang+'.html')).write_text(page)
(web/'index.html').write_text((web/'en.html').read_text())
print('Built interactive multilingual showcase')
