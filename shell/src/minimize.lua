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
    -- follow_mouse 2: only a click moves the keyboard, but the pointer still belongs to
    -- what is under it. With 0 nothing is told that the pointer left for another
    -- window, so the Dock kept its icon magnified and labelled.
    function wm.select(mode)
        if mode~='macos' and mode~='tiled' and mode~='canvas' and mode~='scrolling' then error('Unknown window mode') end
        local ws=hl.get_active_special_workspace() or hl.get_active_workspace()
        if not ws then return end
        local key=ws.special and ws.name or tostring(ws.id)
        local path=stateDirectory..'/state-'..key
        local file=assert(io.open(path..'.tmp','w'));file:write(mode..'\n');file:close();assert(os.rename(path..'.tmp',path))
        for _,w in ipairs(hl.get_workspace_windows(ws)) do applyMode(w,ws) end
        hl.workspace_rule({workspace=ws.special and ws.name or tostring(ws.id),layout=mode=='scrolling' and 'scrolling' or 'dwindle'})
        if not ws.special then hl.config({input={follow_mouse=mode=='macos' and 2 or 1}}) end
        wm.publish()
    end
    local function raise(w)hl.dispatch(hl.dsp.window.alter_zorder({mode='top',window=selector(w)}))end
    function wm.minimize(address)
        local w=window(address)
        -- The workspace is the truth: a record can outlive a window that another
        -- route brought back, and must not block minimizing it again.
        if not normal(w) then return false end
        wm.minimized[address]={workspace=w.workspace.id,pid=w.pid}
        hl.dispatch(hl.dsp.window.set_prop({prop='no_anim',value='1',window=selector(w)}))
        -- Persist order and original workspace across shell and Lua restarts.
        wm.serial=math.max((wm.serial or 0)+1,os.time()*1000)
        local cls='qimin_'..wm.serial..'_'..w.workspace.id
        hl.dispatch(hl.dsp.window.move({workspace='special:hidden_'..cls,window=selector(w),follow=false}))
        return true
    end
    -- focus=false: the user moved on to another window during the animation.
    function wm.restore(address,focus)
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
        if focus~=false then
            hl.dispatch(hl.dsp.focus({workspace=destination.id}))
            hl.dispatch(hl.dsp.focus({window=selector(w)}))
            raise(w)
        end
        return true
    end
    -- The one way to go to a window (switcher, Cmd+`). The state is read here, at
    -- the moment of use: copies kept by the shell are late after a minimize.
    function wm.activate(address)
        local w=window(address)
        if not w then return false end
        local name=w.workspace and tostring(w.workspace.name) or ''
        if name:match('^special:hidden_qimin_') then wm.request(address,true);return true end
        if name:match('^special:hidden_') then
            local mac=hl._quickintoshMacState
            if mac and mac.unhide then mac.unhide(address);return true end
            return wm.restore(address)
        end
        hl.dispatch(hl.dsp.focus({window=selector(w)}))
        raise(w)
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
    -- Restoring has many routes: a drag, the application's own button, a shortcut. The timer
    -- skips the moment in which a move between workspaces takes the state off and back on.
    hl.on('window.fullscreen',function(w)
        if not w or w.fullscreen~=0 then return end
        local address=w.address
        hl.timer(function()
            local live=window(address)
            if not live or live.fullscreen~=0 then return end
            for _,tag in ipairs(live.tags or {}) do
                if tag=='quickintosh-maximized' then hl.dispatch(hl.dsp.window.tag({tag='-quickintosh-maximized',window=selector(live)})) end
            end
            -- One that was fullscreen when the mode was applied still has to follow it.
            if normal(live) and not live.floating and modeFor(live.workspace)=='macos' then applyMode(live,live.workspace) end
        end,{timeout=1,type='oneshot'})
    end)
    hl.on('window.close',function(w)if w then wm.minimized[w.address]=nil end end)
    -- An application can activate itself while minimized or hidden (a notification, a
    -- link opened elsewhere). Hyprland then opens its parking workspace as an overlay
    -- that keeps the focus, so return the window to the desktop. The timer leaves the
    -- focus change that opened it finished first.
    local function parked(space)return space and tostring(space.name):match('^special:hidden_') end
    hl.on('workspace.special_active',function(space)
        if not parked(space) then return end
        hl.timer(function()
            local open=hl.get_active_special_workspace()
            if not parked(open) then return end
            local focused=hl.get_active_window()
            local target
            for _,w in ipairs(hl.get_windows())do
                if w.workspace and w.workspace.name==open.name and (not target or focused and w.address==focused.address) then target=w end
            end
            if not target then return end
            local mac=hl._quickintoshMacState
            if mac and mac.unhide and not tostring(open.name):match('^special:hidden_qimin_') then mac.unhide(target.address)
            else wm.restore(target.address) end
        end,{timeout=1,type='oneshot'})
    end)
    if managed then return wm end
    -- Hyprland focuses without raising, which left the chosen window typing from
    -- behind another one. Focus only follows a click or a command in this mode.
    hl.on('window.active',function(w)
        if w and w.workspace and modeFor(w.workspace)=='macos' then raise(w) end
    end)
    hl.on('workspace.active',function(ws)if ws and not ws.special then hl.config({input={follow_mouse=modeFor(ws)=='macos' and 2 or 1}}) end;wm.publish() end)
    local ws=hl.get_active_workspace()
    if ws then hl.config({input={follow_mouse=modeFor(ws)=='macos' and 2 or 1}}) end
    hl.on('monitor.focused',wm.publish)
    wm.publish()
    return wm
end
return M
