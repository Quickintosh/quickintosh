local root=assert(arg[1])
local calls={}
local ws={id=1,name='1',special=false}
local w={address='0xabc',pid=45,class='editor',workspace=ws,fullscreen=0,mapped=true}
local hl={_quickintoshWM=nil}
local function proxy(path)return setmetatable({},{__index=function(_,key)return proxy(path..'.'..key)end,__call=function(_,args)return{kind=path,args=args}end})end
hl.dsp=proxy('dsp')
hl.get_windows=function()return{w}end
hl.get_workspace_windows=function()return{w}end
hl.get_active_workspace=function()return ws end
hl.get_active_special_workspace=function()return nil end
hl.config=function()end;hl.on=function()end;hl.workspace_rule=function()end;hl.exec_cmd=function()end
hl.dispatch=function(d)table.insert(calls,d)end
local mode='macos'
local wm=dofile(root..'/modules/hyprland-lua/macos-windows.lua').install(hl,function()return mode end,function()end,'/tmp')
assert(wm.mode()=='macos')
assert(wm.minimize(w.address))
assert(wm.minimized[w.address].workspace==1)
assert(calls[2].args.workspace=='special:hidden_editor')
assert(wm.minimize(w.address)==false,'No double minimize')
calls={};assert(wm.restore(w.address));assert(calls[2].args.workspace==1)
assert(wm.minimized[w.address]==nil)
assert(not wm.restore(w.address))
wm.minimize(w.address);w.pid=46;assert(not wm.restore(w.address),'PID reuse must not restore a different client')
mode='tiled';assert(not wm.minimize(w.address))
mode='macos';w.workspace={id=-2,name='special:right',special=true};assert(not wm.minimize(w.address))
w.workspace=ws;calls={};wm.zoom(w.address,false)
assert(calls[1].args.internal==1 and calls[1].args.client==0,'Maximize keeps client decorated')
w.fullscreen=1;calls={};wm.zoom(w.address,false);assert(calls[1].args.internal==0)
calls={};wm.zoom(w.address,true);assert(calls[1].args.mode=='full')
print('PASS reversible minimize, workspace/PID identity, classic fallback, decorated maximize and fullscreen')
