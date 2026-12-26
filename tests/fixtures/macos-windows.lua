local root=assert(arg[1])
local getenv=os.getenv
os.getenv=function(key)if key=='XDG_RUNTIME_DIR' then return assert(arg[2]) end;if key=='QUICKINTOSH_CLI' then return '/test/quickintosh' end return getenv(key)end
local calls={}
local events={}
local ws={id=1,name='1',special=false}
local w={address='0xabc',pid=45,class='editor',workspace=ws,fullscreen=0,mapped=true}
local hl={_quickintoshWM=nil}
local function proxy(path)return setmetatable({},{__index=function(_,key)return proxy(path..'.'..key)end,__call=function(_,args)return{kind=path,args=args}end})end
hl.dsp=proxy('dsp')
hl.get_windows=function()return{w}end
hl.get_workspace_windows=function()return{w}end
hl.get_active_workspace=function()return ws end
hl.get_active_special_workspace=function()return nil end
hl.timer=function(callback,opts)return {callback=callback,opts=opts}end
hl.config=function()end;hl.on=function(event,fn)events[event]=fn end;hl.workspace_rule=function()end;hl.exec_cmd=function()end
hl.dispatch=function(d)table.insert(calls,d)end
local mode='macos'
local wm=dofile(root..'/modules/hyprland-lua/macos-windows.lua').install(hl,function()return mode end,function()end,assert(arg[2]))
assert(wm.mode()=='macos')
assert(wm.minimize(w.address))
assert(wm.minimized[w.address].workspace==1)
assert(calls[2].args.workspace:match('^special:hidden_qimin_%d+_1$'))
w.workspace={id=-9,name='special:hidden_qimin_1_1',special=true}
assert(wm.minimize(w.address)==false,'No double minimize')
w.workspace=ws
calls={};assert(wm.restore(w.address));assert(calls[2].args.workspace==1)
assert(wm.minimized[w.address]==nil)
assert(wm.restoreTimers[w.address].opts.timeout==50)
wm.restoreTimers[w.address].callback()
assert(not wm.restore(w.address))
wm.minimize(w.address)
local previous=ws;ws={id=2,name='2',special=false}
calls={};assert(wm.restore(w.address));assert(calls[2].args.workspace==2,'Restore follows the workspace currently in use')
assert(calls[#calls-2].kind=='dsp.focus' and calls[#calls-2].args.workspace==2,'Focus stays on the current workspace')
assert(calls[#calls].kind=='dsp.window.alter_zorder','A restored window comes back in front')
ws=previous
wm.minimize(w.address);w.pid=46;assert(not wm.restore(w.address),'PID reuse must not restore a different client')
mode='tiled'
local command
hl.exec_cmd=function(cmd)command=cmd end
events['window.minimize'](w,true)
assert(command=="'/test/quickintosh' ipc call windowManager minimize 0xabc")
assert(wm.minimize(w.address),'Buttons also minimize tiled applications');assert(wm.restore(w.address))
mode='macos';w.workspace={id=-2,name='special:right',special=true};assert(not wm.minimize(w.address))
w.workspace=ws;calls={};wm.zoom(w.address,false)
assert(calls[1].args.internal==1 and calls[1].args.client==0,'Maximize keeps client decorated')
w.fullscreen=1;calls={};wm.zoom(w.address,false);assert(calls[1].args.internal==0)
calls={};wm.zoom(w.address,true);assert(calls[1].args.mode=='full')
-- A focused window is never left behind another one (Dock, Cmd+`, notifications, menus).
mode='macos';w.fullscreen=0;calls={};events['window.active'](w,0)
assert(#calls==1 and calls[1].kind=='dsp.window.alter_zorder' and calls[1].args.mode=='top' and calls[1].args.window=='address:0xabc','Focus raises')
calls={};events['window.active'](nil,0);assert(#calls==0)
mode='tiled';events['window.active'](w,0);assert(#calls==0,'Tiled layouts keep their own stacking')
mode='macos'
-- Activation reads the live workspace, never a cached one.
calls={};assert(wm.activate(w.address));assert(calls[1].kind=='dsp.focus' and calls[1].args.window=='address:0xabc')
assert(calls[2].kind=='dsp.window.alter_zorder')
assert(not wm.activate('0xdead'))
command=nil;hl.exec_cmd=function(cmd)command=cmd end
w.workspace={id=-9,name='special:hidden_qimin_5_1',special=true};calls={};assert(wm.activate(w.address))
assert(command:match('windowManager restore 0xabc$') and #calls==0,'A minimized window is restored with its animation')
w.workspace={id=-8,name='special:hidden_editor',special=true}
local unhidden;hl._quickintoshMacState={unhide=function(a)unhidden=a end};assert(wm.activate(w.address));assert(unhidden=='0xabc','Hidden applications are shown again')
hl._quickintoshMacState=nil;w.workspace=ws
print('PASS reversible minimize, workspace/PID identity, classic fallback, decorated maximize and fullscreen')

mode='scrolling';events['monitor.focused']()
local status=assert(io.open(arg[2]..'/quickintosh-window-mode'))
assert(status:read('*l')=='scrolling','Publish current mode instead of relying on eval print')
status:close()

-- Minimize bookkeeping against windows that really change workspace.
do
 mode='macos'
 local here={id=1,name='1',special=false};ws=here
 local a={address='0xa',pid=1,class='editor',workspace=here,fullscreen=0}
 local b={address='0xb',pid=2,class='browser',workspace=here,fullscreen=0}
 local log={}
 hl.get_windows=function()return{a,b}end
 hl.timer=function(callback,opts)callback();return{callback=callback,opts=opts}end
 hl.dispatch=function(d)
  local args=type(d.args)=='table' and d.args or {}
  local target=args.window=='address:0xa' and a or args.window=='address:0xb' and b
  log[#log+1]=d.kind..(target and ':'..target.address or '')
  if d.kind=='dsp.window.move' and target then
   target.workspace=type(args.workspace)=='string' and {id=-9,name=args.workspace,special=true} or here
  end
 end
 local function did(entry)for _,v in ipairs(log)do if v==entry then return true end end return false end
 local function clear()for i=#log,1,-1 do log[i]=nil end end
 assert(wm.minimize('0xa') and not wm.minimize('0xa'));clear()
 assert(wm.restore('0xa',false) and not did('dsp.focus:0xa') and not did('dsp.focus'),'A superseded restore must not steal focus')
 assert(wm.minimize('0xa'));a.workspace=here
 assert(wm.minimize('0xa'),'A window shown by another route can be minimized again');clear()
 assert(wm.restore('0xa') and did('dsp.focus:0xa') and did('dsp.window.alter_zorder:0xa'))
 -- An application activating itself opens its parking workspace as an overlay.
 wm.minimize('0xa')
 hl.get_active_window=function()return a end
 hl.get_active_special_workspace=function()return a.workspace.special and a.workspace or nil end
 events['workspace.special_active'](a.workspace)
 assert(a.workspace==here and not wm.minimized['0xa'],'Parking workspaces are never left open')
 a.workspace={id=-7,name='special:left',special=true}
 events['workspace.special_active'](a.workspace);events['workspace.special_active'](nil)
 assert(a.workspace.name=='special:left','User scratchpads are left alone')
 print('PASS superseded restore, stale minimize state and parked activation')
end

-- One maximized window per workspace: the one that made room is maximized again when the user goes back to it.
do
 mode='macos'
 local here={id=1,name='1',special=false};ws=here
 local a={address='0xa',pid=1,class='editor',workspace=here,fullscreen=0,floating=true}
 local b={address='0xb',pid=2,class='browser',workspace=here,fullscreen=0,floating=true}
 local timers,tags={},{}
 hl.get_windows=function()return{a,b}end;hl.get_workspace_windows=hl.get_windows
 hl.get_active_window=function()return a end;hl.get_active_special_workspace=function()return nil end
 hl.timer=function(callback)timers[#timers+1]=callback;return{}end
 local function settle()local due=timers;timers={};for _,callback in ipairs(due)do callback()end end
 -- What Hyprland does with a request, whoever made it: a button, a shortcut or this file.
 local function set(w,state)
  for _,other in ipairs({a,b})do
   if state~=0 and other~=w and other.fullscreen~=0 then other.fullscreen=0;events['window.fullscreen'](other)end
  end
  w.fullscreen=state;events['window.fullscreen'](w)
 end
 hl.dispatch=function(d)
  local target=type(d.args)=='table' and (d.args.window=='address:0xa' and a or d.args.window=='address:0xb' and b)
  if not target then return end
  if d.kind=='dsp.window.fullscreen_state' then set(target,d.args.internal) end
  if d.kind=='dsp.window.tag' then tags[target.address]=d.args.tag:sub(1,1)=='+' or nil;target.tags=tags[target.address] and {'quickintosh-maximized'} or {} end
 end
 local ways={button=function(w)set(w,1)end,zoom=function(w)wm.zoom(w.address,false)end}
 for first,maximize in pairs(ways)do for second,also in pairs(ways)do
  local name=first..', then '..second
  maximize(a);settle();also(b);settle()
  assert(a.fullscreen==0 and b.fullscreen==1 and not tags['0xa'],name)
  events['window.active'](a);settle()
  assert(a.fullscreen==1 and b.fullscreen==0,name..': the first one is maximized again')
  events['window.active'](b);settle()
  assert(b.fullscreen==1 and a.fullscreen==0,name..': and so is the second')
  set(b,0);settle();events['window.active'](b);settle()
  assert(b.fullscreen==0 and not tags['0xb'],name..': a window restored by hand stays restored')
  events['window.active'](a);settle();set(a,0);settle()
 end end
 -- A video on top of a maximized window, then another maximized window.
 set(a,1);set(a,2);settle();set(b,1);settle();events['window.active'](a);settle()
 assert(a.fullscreen==1,'Fullscreen does not end the maximized state below it')
 set(a,0);settle();set(b,2);settle();set(a,1);settle();events['window.active'](b);settle()
 assert(b.fullscreen==0,'Fullscreen alone is not maximized')
 -- Moving a maximized window to another workspace takes the state off and back on.
 set(a,1);wm.zoom('0xa',false);wm.zoom('0xa',false);settle()
 assert(a.fullscreen==1 and tags['0xa'],'The tag survives a state that comes back at once')
 events['window.close'](a);assert(not wm.maximized['0xa'] and not wm.covered['0xa'])
 print('PASS two maximized windows, whatever maximized them')
end
