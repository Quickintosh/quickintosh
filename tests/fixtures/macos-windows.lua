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
assert(wm.minimize(w.address)==false,'No double minimize')
calls={};assert(wm.restore(w.address));assert(calls[2].args.workspace==1)
assert(wm.minimized[w.address]==nil)
assert(wm.restoreTimers[w.address].opts.timeout==50)
wm.restoreTimers[w.address].callback()
assert(not wm.restore(w.address))
wm.minimize(w.address)
local previous=ws;ws={id=2,name='2',special=false}
calls={};assert(wm.restore(w.address));assert(calls[2].args.workspace==2,'Restore follows the workspace currently in use')
assert(calls[#calls-1].args.workspace==2,'Focus stays on the current workspace')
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
print('PASS reversible minimize, workspace/PID identity, classic fallback, decorated maximize and fullscreen')

mode='scrolling';events['monitor.focused']()
local status=assert(io.open(arg[2]..'/quickintosh-window-mode'))
assert(status:read('*l')=='scrolling','Publish current mode instead of relying on eval print')
status:close()
