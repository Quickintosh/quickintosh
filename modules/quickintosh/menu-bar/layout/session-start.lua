-- A compositor-start event only: never focus a workspace on a config reload,
-- shell restart or unlock. Each monitor keeps its other workspaces/windows.
QuickintoshStartWorkspace = hl.on('hyprland.start', function()
    if RICE_MANAGER_PROFILE == nil or RICE_MANAGER_PROFILE == 'quickintosh' then
        hl.dispatch(hl.dsp.focus({workspace=1}))
    end
end)
