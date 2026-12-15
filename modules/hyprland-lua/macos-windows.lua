-- Floating desktop policy and reversible, compositor-owned minimize state.
local M={}
function M.install(hl, modeFor, applyMode, stateDirectory)
    local wm=hl._quickintoshWM or {minimized={}}
    hl._quickintoshWM=wm
    local function selector(w)return 'address:'..w.address end
    local function window(address)for _,w in ipairs(hl.get_windows())do if w.address==address then return w end end end
    local function normal(w)return w and w.workspace and not w.workspace.special end
    local function request(address,restore)
        if not tostring(address):match('^0x%x+$') then return end
        hl.exec_cmd('quickintosh ipc call windowManager '..(restore and 'restore ' or 'minimize ')..address)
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
    function wm.prepareCapture(address)
        local w=window(address)
        if not normal(w) then return end
        local active=hl.get_active_workspace()
        if w.workspace.visible==false or (w.workspace.visible==nil and (not active or active.id~=w.workspace.id)) then return end
        local info=hl.plugin and hl.plugin.hyprbars and hl.plugin.hyprbars.prepare_capture(address) or {top=0,radius=0}
        if not info then return end
        local runtime=os.getenv('XDG_RUNTIME_DIR');if not runtime then return end
        local path=runtime..'/quickintosh-genie-frame.json'
        local file=io.open(path..'.tmp','w')
        if file then
            file:write(string.format('{"address":"%s","pid":%d,"top":%d,"radius":%.3f}',address,w.pid,info.top or 0,info.radius or 0))
            file:close();os.rename(path..'.tmp',path)
        end
    end
    function wm.minimize(address)
        local w=window(address)
        if not normal(w) or wm.minimized[address] then return false end
        wm.minimized[address]={workspace=w.workspace.id,pid=w.pid}
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        local cls=(w.class or 'app'):lower():gsub('[^a-z0-9]','')
        hl.dispatch(hl.dsp.window.move({workspace='special:hidden_'..cls,window=selector(w),follow=false}))
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='0',window=selector(w)}))
        return true
    end
    function wm.restore(address)
        local w=window(address);local saved=wm.minimized[address]
        if not w then wm.minimized[address]=nil;return false end
        if saved and w.pid~=saved.pid then wm.minimized[address]=nil;return false end
        if not saved then
            if not w.workspace or not tostring(w.workspace.name):match('^special:hidden_') then return false end
            local ws=hl.get_active_workspace();if not ws then return false end
            saved={workspace=ws.id,pid=w.pid}
        end
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        hl.dispatch(hl.dsp.window.move({workspace=saved.workspace,window=selector(w),follow=false}))
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='0',window=selector(w)}))
        wm.minimized[address]=nil
        hl.dispatch(hl.dsp.focus({workspace=saved.workspace}))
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
        if on and normal(w) and modeFor(w.workspace)=='macos' then request(w.address,false) end
        if not on and w and wm.minimized[w.address] then request(w.address,true) end
    end)
    hl.on('window.close',function(w)if w then wm.minimized[w.address]=nil end end)
    hl.on('workspace.active',function(ws)if ws and not ws.special then hl.config({input={follow_mouse=modeFor(ws)=='macos' and 0 or 1}}) end;wm.publish() end)
    local ws=hl.get_active_workspace()
    if ws then hl.config({input={follow_mouse=modeFor(ws)=='macos' and 0 or 1}}) end
    hl.on('monitor.focused',wm.publish)
    wm.publish()
    return wm
end
return M
