-- Floating desktop policy and reversible, compositor-owned minimize state.
local M={}
function M.install(hl, modeFor, applyMode, stateDirectory, managed)
    local wm=hl._quickintoshWM or {minimized={}}
    hl._quickintoshWM=wm
    local function selector(w)return 'address:'..w.address end
    local function window(address)for _,w in ipairs(hl.get_windows())do if w.address==address then return w end end end
    local function normal(w)return w and w.workspace and not w.workspace.special end
    local cli=os.getenv('QUICKINTOSH_CLI')
    if not cli or cli=='' then
        local private=(os.getenv('HOME') or '')..'/.local/share/quickintosh/bin/quickintosh'
        local file=io.open(private,'r')
        if file then file:close();cli=private else cli='quickintosh' end
    end
    local ipc="'"..cli:gsub("'","'\\''").."' ipc call windowManager "
    function wm.request(address,restore)
        if not tostring(address):match('^0x%x+$') then return end
        hl.exec_cmd(ipc..(restore and 'restore ' or 'minimize ')..address)
    end
    function wm.mode()
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        return modeFor(ws)
    end
    function wm.publish()
        local runtime=os.getenv('XDG_RUNTIME_DIR')
        if not runtime then return end
        local path=runtime..'/quickintosh-window-mode'
        local file=io.open(path..'.tmp','w')
        if file then file:write(wm.mode()..'\n');file:close();os.rename(path..'.tmp',path) end
    end
    function wm.select(mode)
        if mode~='macos' and mode~='tiled' and mode~='canvas' and mode~='scrolling' then error('Unknown window mode') end
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        if not ws then return end
        local key=ws.special and ws.name or tostring(ws.id)
        local path=stateDirectory..'/state-'..key
        local file=assert(io.open(path..'.tmp','w'));file:write(mode..'\n');file:close();assert(os.rename(path..'.tmp',path))
        for _,w in ipairs(hl.get_workspace_windows(ws)) do applyMode(w,ws) end
        hl.workspace_rule({workspace=ws.special and ws.name or tostring(ws.id),layout=mode=='scrolling' and 'scrolling' or 'dwindle'})
        if not ws.special then hl.config({input={follow_mouse=mode=='macos' and 0 or 1}}) end
        wm.publish()
    end
    function wm.minimize(address)
        local w=window(address)
        if not normal(w) or wm.minimized[address] then return false end
        wm.minimized[address]={workspace=w.workspace.id,pid=w.pid}
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        -- Persist order and original workspace across shell and Lua restarts.
        wm.serial=math.max((wm.serial or 0)+1,os.time()*1000)
        local cls='qimin_'..wm.serial..'_'..w.workspace.id
        hl.dispatch(hl.dsp.window.move({workspace='special:hidden_'..cls,window=selector(w),follow=false}))
        return true
    end
    function wm.restore(address)
        local w=window(address);local saved=wm.minimized[address]
        if not w then wm.minimized[address]=nil;return false end
        if saved and w.pid~=saved.pid then wm.minimized[address]=nil;return false end
        if not saved then
            if not w.workspace or not tostring(w.workspace.name):match('^special:hidden_') then return false end
            local ws=hl.get_active_workspace();if not ws then return false end
            local origin=tostring(w.workspace.name):match('^special:hidden_qimin_%d+_(%d+)$')
            saved={workspace=tonumber(origin) or ws.id,pid=w.pid}
        end
        local destination=hl.get_active_workspace()
        if not destination or destination.special then return false end
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        hl.dispatch(hl.dsp.window.move({workspace=destination.id,window=selector(w),follow=false}))
        wm.minimized[address]=nil
        wm.restoreTimers=wm.restoreTimers or {}
        local pid=w.pid
        wm.restoreTimers[address]=hl.timer(function()
            local live=window(address)
            if live and live.pid==pid and not wm.minimized[address] then
                hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='0',window=selector(live)}))
            end
            wm.restoreTimers[address]=nil
        end,{timeout=50,type='oneshot'})
        hl.dispatch(hl.dsp.focus({workspace=destination.id}))
        hl.dispatch(hl.dsp.focus({window=selector(w)}))
        return true
    end
    function wm.zoom(address,fullscreen)
        local w=window(address);if not w then return end
        if fullscreen then
            hl.dispatch(hl.dsp.window.fullscreen({mode='full',action='toggle',window=selector(w)}))
        else
            local maximized=w.fullscreen==1
            hl.dispatch(hl.dsp.window.fullscreen_state({internal=maximized and 0 or 1,client=0,action='set',layout_aware=false,window=selector(w)}))
            hl.dispatch(hl.dsp.window.set_prop({prop='sync_fullscreen',value='1',window=selector(w)}))
            hl.dispatch(hl.dsp.window.tag({tag=(maximized and '-' or '+')..'quickintosh-maximized',window=selector(w)}))
        end
    end
    hl.on('window.minimize',function(w,on)
        if on and normal(w) then wm.request(w.address,false) end
        if not on and w and wm.minimized[w.address] then wm.request(w.address,true) end
    end)
    hl.on('window.close',function(w)if w then wm.minimized[w.address]=nil end end)
    if managed then return wm end
    hl.on('workspace.active',function(ws)if ws and not ws.special then hl.config({input={follow_mouse=modeFor(ws)=='macos' and 0 or 1}}) end;wm.publish() end)
    local ws=hl.get_active_workspace()
    if ws then hl.config({input={follow_mouse=modeFor(ws)=='macos' and 0 or 1}}) end
    hl.on('monitor.focused',wm.publish)
    wm.publish()
    return wm
end
return M
