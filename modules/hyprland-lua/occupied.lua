-- Never dispatch a numeric focus speculatively. Hyprland creates missing IDs.
return function(id, direction)
    local current = hl.get_active_workspace()
    if not current then return end
    local candidates = {}
    for _, ws in ipairs(hl.get_workspaces()) do
        if not ws.special and (not id or ws.id == id) and
           (id or (ws.monitor and current.monitor and ws.monitor.name == current.monitor.name)) then
            for _, win in ipairs(hl.get_workspace_windows(ws)) do
                if win.mapped and not win.hidden then
                    if id then
                        if current.id ~= id then hl.dispatch(hl.dsp.focus({workspace=id})) end
                        return
                    end
                    table.insert(candidates, ws)
                    break
                end
            end
        end
    end
    if id or #candidates == 0 then return end
    local function before(a,b)
        if a.id and b.id then return a.id < b.id end
        if a.id or b.id then return a.id ~= nil end
        return a.name < b.name
    end
    table.sort(candidates, before)
    local choice = direction > 0 and candidates[1] or candidates[#candidates]
    for i=1,#candidates do
        local ws = candidates[direction > 0 and i or #candidates-i+1]
        if (direction > 0 and before(current,ws)) or (direction < 0 and before(ws,current)) then
            choice=ws
            break
        end
    end
    if choice.name ~= current.name then
        hl.dispatch(hl.dsp.focus({workspace=choice.id or "name:"..choice.name}))
    end
end
