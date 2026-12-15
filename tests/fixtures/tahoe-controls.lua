local root,config=assert(arg[1]),assert(arg[2])
local getenv=os.getenv
os.getenv=function(key)if key=='XDG_CONFIG_HOME'then return config end return getenv(key)end
local buttons,changes={},{}
local hl={plugin={hyprbars={add_button=function(button)table.insert(buttons,button)end}},config=function(value)table.insert(changes,value)end}
dofile(root..'/modules/hyprland-lua/tahoe-controls.lua').install(hl)
assert(changes[1].plugin.hyprbars.enabled==true,'Traffic lights are enabled by default')
assert(#buttons==3 and buttons[1].icon=='close' and buttons[2].icon=='minimize' and buttons[3].icon=='maximize')
assert(buttons[2].action:match('@WINDOW@'),'Button targets its own window')
hl._quickintoshConfigureControls(false,false)
assert(changes[#changes].plugin.hyprbars.enabled==false)
assert(changes[#changes].plugin.hyprbars.tahoe_dark==false)
assert(#buttons==3,'Theme/toggle changes must not duplicate native controls')
dofile(root..'/modules/hyprland-lua/tahoe-controls.lua').install({plugin={}})
print('PASS default controls, targeted actions, reversible theme/toggle without reload')
