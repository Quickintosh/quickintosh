hl.monitor({output="PRESENT",mode="1920x1080@120",position="0x0",scale=1})
hl.monitor({output="WAYLAND-1",disabled=true})
hl.config({
    input = {
        kb_layout = "us",
        kb_variant = "intl",
        kb_options = "compose:menu",
        follow_mouse = 1,
        mouse_refocus = true, -- Restore pointer focus without requiring a boundary re-entry.
        touchpad = {
            natural_scroll = true,
            disable_while_typing = true,
            clickfinger_behavior = true,
            tap_to_click = true,
        },
        sensitivity = 0,
        accel_profile = "flat",
    },
    cursor = {
        inactive_timeout = 3,
    },
    general = {
        gaps_in = 5,
        gaps_out = 10,
        border_size = 0,

        layout = "dwindle",
        resize_on_border = true,
        extend_border_grab_area = 15,
        hover_icon_on_border = true,
    },
    scrolling = {
        wrap_focus = 1,
        wrap_swapcol = 1,
    },
    decoration = {
        rounding = 12,
        rounding_power = 2,
        active_opacity = 1.0,
        inactive_opacity = 0.9,

        -- Hyprland 0.56 trocou misc:dim_special (bool, off) por
        -- decoration:dim_special (float, default 0.2): abrir a special
        -- escurece o resto da tela, e o dim aparece na transmissao.
        dim_special = 0,
        fullscreen_opacity = 1.0,
        shadow = {
            enabled = true,
            -- A wide, soft, low-alpha shadow. A high alpha with a small range
            -- reads as a hard outline rather than a drop shadow.
            range = 40,
            render_power = 4,
            color = "rgba(00000080)",
        },
        -- Blur is global on this build: there is no positive per-window blur
        -- field (only `no_blur` to opt out). Windows with compositor opacity
        -- < 1 get blurred; the rules below keep kitty/browsers/Discord under it.
        blur = {
            enabled = true,
            size = 16,
            passes = 5,
            vibrancy = 0.1696,
            noise = 0.01,
            contrast = 0.9,
            brightness = 1.0,
            popups = true,
            popups_ignorealpha = 0.5,
        },
    },
    misc = {
        disable_hyprland_logo = true,
        disable_splash_rendering = true,
        mouse_move_enables_dpms = true,
        enable_swallow = true,
        swallow_regex = "^(kitty)$",
    },
    animations = {
        enabled = true,
    },
})

hl.curve("wind",   { type = "bezier", points = { {0.05, 0.9}, {0.1, 1.05} } })
hl.curve("winIn",  { type = "bezier", points = { {0.1, 1.1},  {0.1, 1.1}  } })
hl.curve("winOut", { type = "bezier", points = { {0.3, -0.3}, {0, 1}      } })
hl.curve("linear", { type = "bezier", points = { {0.0, 0.0},  {1.0, 1.0}  } })
hl.curve("emphasizedDecel", { type = "bezier", points = { {0.05, 0.7}, {0.1, 1} } })
hl.curve("emphasizedAccel", { type = "bezier", points = { {0.3, 0}, {0.8, 0.15} } })

hl.animation({ leaf = "windows",     enabled = true, speed = 6,  bezier = "wind",   style = "slide" })
hl.animation({ leaf = "windowsOut",  enabled = true, speed = 6,  bezier = "winOut", style = "slide" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 4,  bezier = "wind" })
hl.animation({ leaf = "fade",        enabled = true, speed = 4,  bezier = "wind" })
hl.animation({ leaf = "fadeDim",     enabled = true, speed = 6,  bezier = "winIn" })
hl.animation({ leaf = "workspaces",  enabled = true, speed = 5,  bezier = "wind" })
hl.animation({ leaf = "border",      enabled = true, speed = 10, bezier = "default" })
hl.animation({ leaf = "borderangle", enabled = true, speed = 8,  bezier = "default" })
hl.animation({
    leaf = "specialWorkspaceIn",
    enabled = true,
    speed = 2.8,
    bezier = "emphasizedDecel",
    style = "slidevert"
})
hl.animation({
    leaf = "specialWorkspaceOut",
    enabled = true,
    speed = 1.2,
    bezier = "emphasizedAccel",
    style = "slidevert"
})


hl.window_rule({name="presentation-float",match={class=".*"},float=true,center=true})
hl.window_rule({name="presentation-settings",match={class="^org[.]quickintosh[.]Settings$"},float=true,center=true,opacity="1.0 1.0",tag="+hyprglass_enabled"})
hl.window_rule({name="presentation-player",match={title="^Quickintosh Floating Player$"},float=true,center=true,rounding=28,opacity="1.0 1.0",tag="+hyprglass_enabled"})
hl.window_rule({name="presentation-quicklook",match={title=".*Quick Look.*"},float=true,center=true,opacity="1.0 1.0",tag="+hyprglass_enabled"})
if hl.plugin.hyprglass then hl.plugin.hyprglass.config({enabled=true,default_preset="pomme",windows={background_cache=false,live_resample=true,live_resample_fps=0},layers={enabled=true}}) end
-- Generated native material profiles. Do not edit.
if hl.plugin.hyprglass then hl.plugin.hyprglass.preset("quickintosh-dock",{["inherits"]="pomme",["blur_strength"]=0.65,["bevel_strength"]=0.18,["specular_strength"]=0.22,["dark"]={["brightness"]=1.0,["contrast"]=1.0,["tint_color"]=0},["light"]={["brightness"]=1.0,["contrast"]=1.0,["tint_color"]=0}});hl.plugin.hyprglass.preset("quickintosh-island",{["inherits"]="pomme",["blur_strength"]=0.65,["bevel_strength"]=0.18,["specular_strength"]=0.22,["dark"]={["brightness"]=1.0,["contrast"]=1.0,["tint_color"]=0},["light"]={["brightness"]=1.0,["contrast"]=1.0,["tint_color"]=0}});hl.plugin.hyprglass.preset("quickintosh-ui-menubar",{["inherits"]="subtle",["blur_strength"]=8,["refraction_strength"]=0,["lens_distortion"]=0,["chromatic_aberration"]=0,["fresnel_strength"]=0,["specular_strength"]=0,["bevel_strength"]=0});hl.plugin.hyprglass.layer("quickintosh-quickshot-controls",{["mask_mode"]="contour",["mask_threshold"]=0.18,["live_resample"]=true});hl.plugin.hyprglass.layer("quickintosh-sharing-panel",{["mask_mode"]="contour",["mask_threshold"]=0.18,["live_resample"]=true});hl.plugin.hyprglass.layer("quickintosh-status-popover",{["mask_mode"]="contour",["mask_threshold"]=0.18,["live_resample"]=true});hl.plugin.hyprglass.layer("quickintosh-island-dashboard",{["preset"]="quickintosh-island",["mask_mode"]="contour",["mask_threshold"]=0.004,["mask_feather"]=0.16,["live_resample"]=true});hl.plugin.hyprglass.layer("quickshell:dock",{["preset"]="quickintosh-dock",["mask_mode"]="contour",["mask_threshold"]=0.015,["live_resample"]=true});hl.plugin.hyprglass.layer("quickshell",{["preset"]="quickintosh-ui-menubar",["mask_mode"]="contour",["mask_threshold"]=0.001,["live_resample"]=true,["exclude"]=true}) end

if hl.plugin.hyprglass then
hl.plugin.hyprglass.layer("quickshell:cc",{preset="quickintosh-dock",mask_mode="contour",mask_threshold=0.004,live_resample=true})
hl.plugin.hyprglass.layer("quickshell:notifcenter",{preset="pomme",mask_mode="contour",mask_threshold=0.004,live_resample=true})
hl.plugin.hyprglass.layer("quickintosh:notification-banners",{preset="pomme",mask_mode="contour",mask_threshold=0.004,live_resample=true})
hl.plugin.hyprglass.layer("quickshell:spotlight",{preset="pomme",mask_mode="contour",mask_threshold=0.004,live_resample=true})
hl.plugin.hyprglass.layer("quickshell:applemenu",{preset="pomme",mask_mode="contour",mask_threshold=0.004,live_resample=true})
hl.plugin.hyprglass.layer("quickshell:globalmenu",{preset="pomme",mask_mode="contour",mask_threshold=0.004,live_resample=true})
hl.plugin.hyprglass.layer("quickshell:statusmenu",{preset="pomme",mask_mode="contour",mask_threshold=0.004,live_resample=true})
end
