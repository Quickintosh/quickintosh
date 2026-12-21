-- Run from the repository root with lua tests/test_workspace_navigation.lua.
local navigate = dofile("modules/hyprland-lua/occupied.lua")
local function desktop(id, output)
    return {id = id, name = tostring(id), monitor = {name = output or "A"}}
end
local current = desktop(1)
local spaces = {current, desktop(2), desktop(3, "B"), desktop(4), desktop(6)}
local windows = {
    [1] = {{mapped = true}},
    [2] = {},
    [3] = {{mapped = true}},
    [4] = {{mapped = true, hidden = true}, {mapped = false}},
    [6] = {{mapped = true}},
}
local target
hl = {
    get_active_workspace = function() return current end,
    get_workspaces = function() return spaces end,
    get_workspace_windows = function(ws) return windows[ws.id] end,
    dsp = {focus = function(spec) return spec.workspace end},
    dispatch = function(workspace) target = workspace end,
}
local function expect(id, direction, expected)
    target = nil
    navigate(id, direction)
    assert(target == expected, ("expected %s, got %s"):format(tostring(expected), tostring(target)))
end

expect(9, nil, 9) -- missing
expect(2, nil, 2) -- empty
expect(6, nil, 6) -- occupied
expect(1, nil, nil) -- already focused
expect(nil, 1, 6) -- skip empty, hidden and foreign workspaces
current = desktop(5)
expect(nil, -1, 1)
expect(nil, 1, 6)
current = spaces[5]
expect(nil, 1, 1) -- wrap
print("PASS numeric workspace creation and occupied-only cycling")
