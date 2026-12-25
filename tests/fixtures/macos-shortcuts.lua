-- Execute the production bindings against a deterministic compositor model.
local root=assert(arg[1]);local profile=arg[2] or 'macos'
local binds,dispatches={},{}
local windows={
 {address='0x1',pid=10,class='editor',workspace={id=1,name='1'},mapped=true},
 {address='0x2',pid=11,class='editor',workspace={id=2,name='2'},mapped=true},
 {address='0x3',pid=12,class='browser',workspace={id=1,name='1'},mapped=true},
}
local focused=windows[1]
local function proxy(path)
 return setmetatable({}, {__index=function(_,key)return proxy(path..'.'..key)end,
 __call=function(_,args)return {kind=path,args=args}end})
end
hl={dsp=proxy('dsp'),plugin=proxy('plugin')}
package.preload['noctalia']=function()return proxy('noctalia')end
for _,name in ipairs({'env','exec_cmd','config','monitor','curve','animation','workspace_rule','window_rule','layer_rule','on'})do hl[name]=function()end end
hl.get_windows=function()return windows end
hl.get_active_window=function()return focused end
hl.get_active_workspace=function()return {id=1,name='1'}end
hl.get_workspaces=function()return {}end
hl.get_workspace_windows=function()return {}end
hl.bind=function(key,action,opts)
 local entry={key=key,action=action,description=opts.description,release=opts.release,opts=opts}
 table.insert(binds,entry)
 return {unbind=function()for i,e in ipairs(binds) do if e==entry then table.remove(binds,i);return end end end}
end
hl.dispatch=function(action)table.insert(dispatches,action)end
local open=io.open
local text=assert(open(root..'/modules/hyprland-lua/hyprland.lua')):read('*a')
local cap={}
for name in text:gmatch('["\']([%w%-]+)["\']')do cap[#cap+1]='["'..name..'"]=true' end
local caps='return {'..table.concat(cap,',')..'}'
io.open=function(path,mode)
 if path:match('/keyboard%-profile$')then return {read=function()return profile end,close=function()end}end
 if path:match('/shortcuts%.tsv$')then
  if arg[3]=='custom' then
   return {lines=function()
    local rows={'Control center\tSUPER + C','Close window\tSUPER + F','Action Ring\tSUPER + ALT + J',
                'Command A\tSUPER + A','Toggle left scratchpad (slide from left)\tCTRL + SUPER + A'}
    local i=0;return function()i=i+1;return rows[i]end
   end,close=function()end}
  end
  return nil
 end
 if path:match('/quickintosh/local%.lua$') and arg[3]=='local' then return {close=function()end}end
 if mode=='w' then return {write=function()end,close=function()end}end
 return nil
end
io.popen=function()return {read=function()return caps end,close=function()end}end
local originalDofile=dofile
dofile=function(path)
 if path:match('macos%-shortcuts.lua$')then return originalDofile(root..'/modules/hyprland-lua/macos-shortcuts.lua')end
 if path:match('/quickintosh/local%.lua$')then return originalDofile(arg[4])end
 if path:match('macos%-windows.lua$')then return {install=function()end}end
 if path:match('remember%-floating.lua$')then return {install=function()return {}end}end
 return {}
end
os.rename=function()end
originalDofile(root..'/modules/hyprland-lua/hyprland.lua')
local expected=#binds
hl._quickintoshReloadBindings()
assert(#binds==expected,'Binding-only reload changed entries '..expected..' to '..#binds)
io.open=open
local function signature(key)
 local mods={};for p in key:gmatch('[^+]+') do mods[#mods+1]=p:match('^%s*(.-)%s*$'):lower() end
 local last=table.remove(mods);table.sort(mods);return table.concat(mods,'+')..':'..last
end
local seen={}
for _,b in ipairs(binds)do
 local id=signature(b.key)..(b.release and ':release' or ':press')
 if profile=='macos' then assert(not seen[id],'duplicate '..b.key..' '..tostring(b.description));seen[id]=b.description end
end
local function key(chord)
 for _,b in ipairs(binds)do if signature(b.key)==signature(chord) and not b.release then return b end end
end
-- The switcher window may not hold the keyboard yet when a quick tap ends.
local function releases(mod,symbol,needed)
 for _,chord in ipairs({mod..' + '..symbol..'_L',mod..' + '..symbol..'_R',mod..' + SHIFT + '..symbol..'_L',mod..' + SHIFT + '..symbol..'_R'})do
  local found
  for _,b in ipairs(binds)do if b.release and signature(b.key)==signature(chord)then found=b end end
  if needed then
   assert(found and found.action.kind=='dsp.global' and found.action.args=='quickshell:switcher-release','missing release '..chord)
   assert(found.opts.non_consuming and found.opts.transparent,'Applications must still see the modifier go up')
  end
 end
end
releases('ALT','Alt',true);releases('SUPER','Super',profile=='macos')
local function invoke(chord)
 local b=assert(key(chord),'missing '..chord);assert(type(b.action)=='function',b.description);dispatches={};b.action();return dispatches
end
if profile=='legacy' then
 assert(key('SUPER + W').description=='Toggle stream scratchpad (top slide)')
 assert(key('SUPER + N').description=='Notification center')
 assert(key('SUPER + SHIFT + S').description:match('Screenshot menu'))
 assert(key('SUPER + C').description=='Control center')
 assert(key('SUPER + SPACE').description=='Toggle infinite desktop')
 assert(key('SUPER + TAB').description=='Stage Manager')
 assert(key('SUPER + SHIFT + TAB').description=='Mission Control')
 assert(key('SUPER + Next').description=='Next workspace')
 assert(key('SUPER + Prior').description=='Previous workspace')
 print('PASS classic defaults')
 return
end
if arg[3]=='local' then
 windows[1].class='kitty';windows[2].class='kitty';windows[3].class='editor';windows[4]={address='0x4',pid=13,class='editor',mapped=true}
 local closed=invoke('SUPER + Q');assert(#closed==1 and closed[1].args.window=='address:0x1','Only the focused window')
 focused=windows[3];assert(#invoke('SUPER + Q')==2,'Other applications still quit')
 print('PASS local.lua also holds after the shortcuts were loaded again')
 return
end
if arg[3]=='custom' then
 assert(key('SUPER + C').description=='Control center')
 assert(key('SUPER + F').description=='Close window')
 assert(key('SUPER + A').description=='Command A')
 assert(key('SUPER + CTRL + A').description=='Toggle left scratchpad (slide from left)')
 local ring=0
 for _,b in ipairs(binds)do if signature(b.key)==signature('SUPER + ALT + J')then ring=ring+1 end end
 assert(ring==2,'Customized Action Ring needs both press and release')
 print('PASS custom shortcuts have priority and preserve paired key release')
 return
end
assert(key('SUPER + C').description=='Command C')
for letter,side in pairs({A='left',W='public',D='right'}) do
 local toggle=key('CTRL + SUPER + '..letter)
 assert(toggle.action.kind=='dsp.exec_cmd' and toggle.action.args:find('toggle-special-'..side..'.sh',1,true),letter)
 assert(key('ALT + SUPER + '..letter).action.args.workspace=='special:'..side)
end
assert(invoke('SUPER + A')[1].args.key=='a')
assert(invoke('SUPER + D')[1].args.key=='d')
assert(invoke('SUPER + N')[1].args.key=='n')
assert(key('CTRL + SUPER + N').description=='Notification center')
assert(key('CTRL + SHIFT + SUPER + N').description=='Toggle night light')
assert(key('SUPER + ALT + S').action.args.workspace=='special:special')
assert(key('CTRL + SHIFT + SUPER + W').description=='Close all application windows')
assert(key('SUPER + SHIFT + S').description:match('Screenshot menu'))
assert(invoke('SHIFT + SUPER + P')[1].args.key=='p')
assert(invoke('SUPER + K')[1].args.key=='k')
assert(key('CTRL + SUPER + slash').action.args:find('settings shortcuts',1,true))
for i=1,9 do
 assert(invoke('CTRL + SUPER + '..i)[1].args.key==tostring(i))
 assert(key('SHIFT + SUPER + '..i).description=='Move window to workspace '..i)
 assert(key('SUPER + '..i).description=='Workspace '..i)
end
assert(key('SUPER + SPACE').description=='Spotlight')
assert(key('SUPER + TAB').description=='Next application (Command)')
assert(key('CTRL + up').description=='Mission Control')
assert(key('F3').description=='Mission Control (F3)')
assert(key('CTRL + SUPER + Q').description=='Lock screen')
assert(key('SUPER + Y').description=='Finder Quick Look')
assert(key('SUPER + U').description=='Command U')
assert(key('SUPER + K').description=='Finder Connect to Server (location)')
assert(key('CTRL + SHIFT + SUPER + D').description=='Toggle dock')
assert(key('CTRL + SUPER + SHIFT + 3').description=='Screenshot display (macOS)')
assert(key('CTRL + SUPER + SHIFT + 4').description=='Screenshot selection (macOS)')
assert(key('CTRL + SUPER + SHIFT + 5').description=='Screenshot and recording controls (macOS)')
assert(key('SUPER + code:49').description=='Next window of application')
local copy=invoke('SUPER + C');assert(copy[1].kind=='dsp.send_shortcut' and copy[1].args.mods=='CTRL')
assert(copy[1].args.window==nil,'Must retain focused layer surface')
focused={address='0x9',class='kitty',pid=13,workspace={id=1}}
assert(invoke('SUPER + W')[1].args.mods=='CTRL SHIFT')
assert(#invoke('SUPER + D')==0,'Terminal must not receive EOF')
assert(#invoke('SUPER + K')==0,'Terminal must not receive Ctrl+K')
copy=invoke('SUPER + C');assert(copy[1].args.mods=='CTRL SHIFT')
assert(#invoke('SUPER + Z')==0,'Terminal must not receive Ctrl+Z')
focused=nil
copy=invoke('SUPER + C');assert(copy[1].args.mods=='CTRL','Forward to shell fields')
focused={address='0x9',class='org.gnome.Nautilus',pid=13,workspace={id=1}}
assert(invoke('SUPER + up')[1].args.mods=='ALT')
assert(invoke('SUPER + D')[1].args.mods=='CTRL ALT SHIFT')
assert(invoke('SUPER + K')[1].args.key=='l')
assert(invoke('SUPER + BackSpace')[1].args.key=='Delete')
focused=windows[1]
assert(invoke('SUPER + W')[1].kind=='dsp.window.close')
for _,class in ipairs({'firefox','org.gnome.Nautilus','Code','VSCodium'}) do
 focused={address='0x9',class=class,pid=13,workspace={id=1}}
 assert(invoke('SUPER + W')[1].args.mods=='CTRL')
end
focused=windows[1]
assert(#invoke('SUPER + Q')==2,'Quit only the active app windows')
assert(#invoke('SUPER + H')==2,'Hide all active app windows')
assert(#invoke('ALT + SUPER + H')==1,'Hide only other apps')
local commands={}
hl.exec_cmd=function(cmd)table.insert(commands,cmd)end
invoke('SUPER + M')
assert(#commands==1 and commands[1]=='quickintosh ipc call windowManager minimize 0x1')
invoke('ALT + SUPER + M')
assert(#commands==3 and commands[3]:match('minimize 0x2$'))
print('PASS '..#binds..' unique bindings, standard app translation, focused layers, terminal safety, Finder, quit/hide/minimize')
