"""Live-language Settings factory caption regression on private compositor."""
import inspect,shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
src=inspect.getsource(base.main);a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    wait(lambda s:s['ready'])
    for lang,expected in [('en','Restore Original Settings'),('pt_BR','Restaurar ajustes originais'),('es','Restaurar ajustes originales')]:
     ipc('language',lang);wait(lambda s:s['lang']==lang);ipc('settings','keyboard');time.sleep(.5);ipc('settings','keyboard');time.sleep(.4)
     state=json.loads(ipc('settingsState'));assert expected in state['texts'],state
     assert not [r for r in state['clipped'] if r['text']==expected],state
     subprocess.run(['grim',str(a.output/f'keyboard-{lang}-{scale}.png')],env=e,check=True,timeout=8)
     report.append(dict(lang=lang,scale=scale,text=expected,fit=True))
     ipc('settings','compositor');time.sleep(.5);state=json.loads(ipc('settingsState'))
     labels={'en':['Choose an application','Choose a rule'],'pt_BR':['Escolha um aplicativo','Escolha uma regra'],'es':['Elige una aplicación','Elige una regla']}[lang]
     assert all(label in state['texts'] for label in labels),state
     assert not [r for r in state['clipped'] if r['text'] in labels],state
     report.append(dict(lang=lang,scale=scale,choices=labels,fit=True));ipc('closeSettings')
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS Settings restore caption translations and fit at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()
