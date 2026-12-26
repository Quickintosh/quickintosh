// A reserved decoration follows server-decorated windows through layout, damage and workspace transforms.
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/Compositor.hpp>
#include <hyprland/src/desktop/state/FocusState.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/window/WindowBackend.hpp>
#include <hyprland/src/desktop/view/window/WindowPresentation.hpp>
#include <hyprland/src/event/EventBus.hpp>
#include <hyprland/src/ipc/s1/S1.hpp>
#include <hyprland/src/layout/LayoutManager.hpp>
#include <hyprland/src/layout/target/WindowTarget.hpp>
#include <hyprland/src/managers/fullscreen/FullscreenController.hpp>
#include <hyprland/src/managers/input/InputManager.hpp>
#include <hyprland/src/render/decorations/IHyprWindowDecoration.hpp>
#include <hyprland/src/render/pass/TexPassElement.hpp>
#include <hyprland/src/desktop/view/window/WindowEffectsController.hpp>
#include <hyprland/src/render/Renderer.hpp>
#include <hyprland/src/render/Texture.hpp>
#include <pango/pangocairo.h>
#include <sstream>
#include <chrono>
#include <fstream>
#include <map>
#include <wayland-server-core.h>
#include <hyprland/src/protocols/XDGShell.hpp>

namespace {
using namespace Render;
using namespace std::chrono;
struct Options {
    bool enabled = true;
    int height = 30, title = 1, opacity = 20, radius = 13;
    bool blur = true, glass = true, doubleClick = true, light = false;
    bool icon = true, dim = true, symbols = true;
    bool operator==(const Options&) const = default;
} config;
HANDLE owner;
SP<IPC::Socket1::SCommand> command;
CHyprSignalListener opened, closed, classChanged, focusChanged, fullscreen, titleChanged, motion, button;
class Title;
std::unordered_map<void*, WP<Title>> bars;

// Only the decoration handshake is relevant. Track weak toplevels, never
// titles or client messages. Unknown clients keep their own decoration.
struct Negotiation {
    WP<CXDGToplevelResource> top;
    bool server = false;
};
std::map<std::pair<wl_client*,uint32_t>,Negotiation> negotiations;
wl_protocol_logger* decorationListener = nullptr;
std::unordered_map<std::string,std::pair<std::string,std::string>> icons;
std::string appKey(PHLWINDOW w) {
    std::string app(w->metadata().appID());
    std::ranges::transform(app,app.begin(),[](unsigned char c){return std::tolower(c);});
    return app;
}
bool compatible(PHLWINDOW w) {
    if (!validMapped(w) || w->backend().parent()) return false;
    const auto t=w->backend().traits();
    if (t.overrideRedirect || t.modal || t.transient || t.preventsFocus || !t.wantsFocus) return false;
    const auto app=appKey(w);
    if (app.empty() || app.starts_with("org.quickintosh") || app.starts_with("quickintosh") ||
        app.starts_with("org.quickshell") || app=="quickshell" || app=="org.gnome.nautilus" ||
        app=="io.github.kolunmi.bazaar" || app=="ardia" || app=="bazaar") return false;
    for(const auto& [id,d]:negotiations)
        if(auto top=d.top.lock();top && top->m_window.lock()==w) return d.server;
    // For clients already mapped at plugin load there may be no handshake.
    if(app=="kitty" || app=="alacritty" || app=="foot" || app=="footclient" ||
       app=="org.wezfurlong.wezterm" || app=="org.kde.konsole") return true;
    if(t.suggestsNoBorder || t.suggestsFloat) return false;
    return app=="org.kde.kate" || app=="org.kde.dolphin" || app=="org.kde.okular" ||
           app=="org.kde.gwenview" || app=="org.kde.kwrite" || app=="vlc" ||
           (w->backend().isX11() && (app=="xterm" || app=="xmessage" || app=="xclock" || app=="gimp"));
}
std::string iconPath(PHLWINDOW w) {
    const auto app=appKey(w);
    if(app=="kitty")return QI_FOLDER;
    auto it=icons.find(app);
    if(it==icons.end())it=icons.find(app.substr(app.rfind('.')+1));
    if(it==icons.end() && (app=="footclient" || app=="foot" || app=="alacritty" || app=="org.wezfurlong.wezterm" || app=="org.kde.konsole"))
        it=icons.find("terminal");
    if(it==icons.end())return QI_GENERIC;
    return config.light ? it->second.first : it->second.second;
}
auto mode(PHLWINDOW w) { return Fullscreen::controller()->getFullscreenModes(w).internal; }
class Title final : public IHyprWindowDecoration {
    CBox assigned;
    SP<ITexture> texture;
    std::string key;
    steady_clock::time_point lastPress{};
    Vector2D lastPoint;
    int hover = -1, pressed = -1;

    CBox global() {
        auto w = owningWindow();
        if (!w) return {};
        return CBox(assigned).translate(g_pDecorationPositioner->getEdgeDefinedPoint(DECORATION_EDGE_TOP, w));
    }
    int hit(Vector2D point) {
        auto box = global();
        if (!box.containsPoint(point) || std::abs(point.y-box.y-box.h/2)>10) return -1;
        for (int n=0;n<3;n++)
            if (std::abs(point.x-box.x-18-20*n)<10) return n;
        return -1;
    }
    void paint(PHLWINDOW w, int width, int height, double scale) {
        const bool active = Desktop::focusState()->isWindowActive(w);
        const bool zoomed = mode(w)==Fullscreen::FSMODE_MAXIMIZED;
        const auto& title = w->metadata().title();
        const std::string app(w->metadata().appID());
        const auto name=app=="kitty" ? "Kitty" : app.substr(app.rfind('.')+1);
        const std::string text=config.title==2 ? "" : config.title==1 && !title.empty() ? std::string(title) : name;
        auto next=std::format("{}:{}:{}:{}:{}:{}:{}:{}:{}",width,height,scale,active,zoomed,hover,pressed,config.light,text);
        if (key==next && texture) return;
        key=next;
        auto surface=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,width,height);
        auto cr=cairo_create(surface);
        cairo_scale(cr,scale,scale);
        const double mid=height/scale/2;
        // One texture keeps the background and controls in the same local
        // space even when the compositor redirects the window into a smaller
        // animation framebuffer. A monitor-space clip would cut the plate.
        const double r=std::min({double(config.radius),mid,width/scale/2});
        cairo_save(cr);
        cairo_new_sub_path(cr);
        cairo_arc(cr,r,r,r,M_PI,1.5*M_PI);
        cairo_arc(cr,width/scale-r,r,r,1.5*M_PI,2*M_PI);
        cairo_line_to(cr,width/scale,2*mid);
        cairo_line_to(cr,0,2*mid);
        cairo_close_path(cr);
        cairo_clip(cr);
        // Only a tint: the window's Liquid Glass below supplies the blur,
        // refraction and rim, so no highlight of its own is painted here.
        const double base=config.light ? 1. : (active ? .135 : .165);
        cairo_set_source_rgba(cr,base,base,config.light ? base : base+.012,config.opacity/100.);
        cairo_paint(cr);
        cairo_restore(cr);
        for (int i=0;i<3;i++) {
            const auto kind=config.dim && !active && (hover<0 || !config.symbols)?"close-backdrop":i==0?"close":i==1?"minimize":zoomed?"restore":"maximize";
            const auto state=!config.symbols?"":pressed==i && hover==i?"-active":hover>=0?"-hover":"";
            auto path=std::format(QI_LIGHTS "/titlebutton-{}{}-dark@2.png",kind,state);
            auto icon=cairo_image_surface_create_from_png(path.c_str());
            if (cairo_surface_status(icon)==CAIRO_STATUS_SUCCESS) {
                cairo_save(cr);
                cairo_translate(cr,18+20*i-6,mid-6);
                cairo_scale(cr,12./cairo_image_surface_get_width(icon),12./cairo_image_surface_get_height(icon));
                cairo_set_source_surface(cr,icon,0,0);
                cairo_paint_with_alpha(cr,!config.dim || active || hover>=0 ? 1:.72);
                cairo_restore(cr);
            }
            cairo_surface_destroy(icon);
        }
        if (config.icon && width/scale>104) {
            auto icon=cairo_image_surface_create_from_png(iconPath(w).c_str());
            if (cairo_surface_status(icon)==CAIRO_STATUS_SUCCESS) {
                cairo_save(cr);
                cairo_translate(cr,76,mid-8);
                cairo_scale(cr,16./cairo_image_surface_get_width(icon),16./cairo_image_surface_get_height(icon));
                cairo_set_source_surface(cr,icon,0,0);
                cairo_paint_with_alpha(cr,active ? 1:.78);
                cairo_restore(cr);
            }
            cairo_surface_destroy(icon);
        }
        if (!text.empty() && width/scale>132) {
            const int left=config.icon?96:76;
            auto layout=pango_cairo_create_layout(cr);
            auto font=pango_font_description_from_string("SF Pro Text Medium 13px");
            pango_layout_set_font_description(layout,font);
            pango_layout_set_single_paragraph_mode(layout,true);
            pango_layout_set_text(layout,text.c_str(),-1);
            pango_layout_set_width(layout,int(width/scale-left-12)*PANGO_SCALE);
            pango_layout_set_ellipsize(layout,PANGO_ELLIPSIZE_END);
            pango_layout_set_alignment(layout,PANGO_ALIGN_LEFT);
            int h;
            pango_layout_get_pixel_size(layout,nullptr,&h);
            cairo_move_to(cr,left,std::round((mid-h/2.)*scale)/scale);
            const double ink=config.light?.09:.97;
            cairo_set_source_rgba(cr,ink,ink,ink,active?.93:.75);
            pango_cairo_show_layout(cr,layout);
            pango_font_description_free(font);
            g_object_unref(layout);
        }
        cairo_destroy(cr);
        cairo_surface_flush(surface);
        texture=g_pHyprRenderer->createTexture(surface);
        cairo_surface_destroy(surface);
    }
  public:
    bool eligible=true;
    explicit Title(PHLWINDOW w):IHyprWindowDecoration(w) {}
    bool visible() {
        auto w=owningWindow();
        return eligible && config.enabled && validMapped(w) && mode(w)!=Fullscreen::FSMODE_FULLSCREEN;
    }
    SDecorationPositioningInfo getPositioningInfo() override {
        SDecorationPositioningInfo info;
        info.policy=DECORATION_POSITION_STICKY;
        info.edges=DECORATION_EDGE_TOP;
        info.reserved=true;
        info.desiredExtents={{0.,visible()?double(config.height):0.},{0,0}};
        return info;
    }
    void onPositioningReply(const SDecorationPositioningReply& r) override { assigned=r.assignedGeometry; }
    eDecorationType getDecorationType() override { return DECORATION_CUSTOM; }
    eDecorationLayer getDecorationLayer() override { return DECORATION_LAYER_OVER; }
    uint64_t getDecorationFlags() override { return DECORATION_ALLOWS_MOUSE_INPUT|DECORATION_PART_OF_MAIN_WINDOW; }
    std::string getDisplayName() override { return "Quickintosh Terminal"; }
    void updateWindow(PHLWINDOW) override { damageEntire(); }
    void damageEntire() override { if (owningWindow() && !assigned.empty()) g_pHyprRenderer->damageBox(global()); }
    void refresh() {
        key.clear();
        damageEntire();
        g_pDecorationPositioner->repositionDeco(this);
        damageEntire();
    }
    void cancelOutside(Vector2D point) {
        if (pressed>=0 && !global().containsPoint(point)) pointer(point,true);
    }
    void pointer(Vector2D p,bool up) {
        int n=visible()?hit(p):-1;
        if (n==hover && !(up && pressed>=0)) return;
        hover=n;
        if (up) pressed=-1;
        damageEntire();
    }
    bool onInputOnDeco(const eInputType type,const Vector2D& point,std::any data) override {
        if (!visible() || type!=INPUT_TYPE_BUTTON) return false;
        const auto& e=std::any_cast<const IPointer::SButtonEvent&>(data);
        if (e.button!=272) return false;
        auto w=owningWindow();
        int n=hit(point);
        if (e.state!=WL_POINTER_BUTTON_STATE_PRESSED) {
            const auto clicked=pressed;
            pointer(point,true);
            if (clicked<0 || clicked!=n) return true;
            if (n==0) w->backend().close();
            if (n==1) Event::bus()->m_events.window.minimize.emit(w,true);
            if (n==2) zoom(w);
            return true;
        }
        Desktop::focusState()->rawWindowFocus(w,Desktop::FOCUS_REASON_CLICK_DOWN);
        if (w->isFloating()) Desktop::windowState()->raise(w);
        hover=pressed=n;
        damageEntire();
        if (n>=0) return true;
        auto now=steady_clock::now();
        if (config.doubleClick && now-lastPress<milliseconds(350) && (point-lastPoint).size()<5) {
            lastPress={};
            zoom(w);
        } else {
            lastPress=now;
            lastPoint=point;
            g_layoutManager->beginDragTarget(w->layoutTarget(),MBIND_MOVE,std::nullopt,true);
        }
        return true;
    }
    static void zoom(PHLWINDOW w) {
        const auto goal=mode(w)==Fullscreen::FSMODE_MAXIMIZED ? Fullscreen::FSMODE_NONE : Fullscreen::FSMODE_MAXIMIZED;
        Fullscreen::controller()->setFullscreenMode(w,goal,goal);
    }
    void draw(CRenderContext& ctx,PHLMONITOR mon,float const& alpha,const SWindowRenderPresentation& presentation) override {
        if (!visible() || assigned.empty()) return;
        auto w=owningWindow();
        auto rect=global();
        rect.translate(presentation.workspaceOffset+presentation.floatingOffset-mon->m_position).scale(mon->m_scale).round();
        if (rect.w<1 || rect.h<1 || rect.w>32768 || rect.h>512) return;
        paint(w,int(rect.w),int(rect.h),mon->m_scale);
        if (!texture) return;
        CTexPassElement::SRenderData fg;
        fg.tex=texture;
        fg.box=rect;
        fg.a=alpha;
        fg.workspacePresentation=presentation;
        // HyprGlass draws the window material through the title and marks
        // the window noblur: Hyprland's cached blur predates decorations and
        // would cover it. Composite over the live glass like the client body.
        // Without Liquid Glass, use Hyprland's blur. As for client surfaces,
        // avoid sampling a redirected animation framebuffer as the backdrop.
        fg.blur=config.blur && (!config.glass || w->shouldBlur(presentation)) && !w->effects().hasActiveTransformers();
        fg.blurA=alpha;
        fg.blurOwner=w;
        g_pHyprRenderer->addPassElement(ctx,makeUnique<CTexPassElement>(fg));
    }
};
void attach(PHLWINDOW w) {
    if(!w)return;
    const bool eligible=compatible(w);
    if(auto it=bars.find(w.get());it!=bars.end()){
        if(auto b=it->second.lock()) { b->eligible=eligible; b->refresh(); return; }
        bars.erase(it);
    }
    if(!eligible)return;
    auto bar=makeShared<Title>(w);
    bars[w.get()]=bar;
    if (!HyprlandAPI::addWindowDecoration(owner,w,std::move(bar))) bars.erase(w.get());
}
void decorationMode(void*,wl_protocol_logger_type direction,const wl_protocol_logger_message* m) {
    const std::string_view type=wl_resource_get_class(m->resource);
    if (type!="zxdg_decoration_manager_v1" && type!="zxdg_toplevel_decoration_v1")return;
    auto client=wl_resource_get_client(m->resource);
    if(type=="zxdg_decoration_manager_v1" && direction==WL_PROTOCOL_LOGGER_REQUEST &&
       m->arguments_count==2 && std::string_view(m->message->name)=="get_toplevel_decoration"){
        auto resource=reinterpret_cast<wl_resource*>(m->arguments[1].o);
        if(!resource || std::string_view(wl_resource_get_class(resource))!="xdg_toplevel")return;
        auto top=CXDGToplevelResource::fromResource(resource);
        std::erase_if(negotiations,[](const auto& item){return !item.second.top.lock();});
        if(top)negotiations[{client,m->arguments[0].n}]={top,false};
        return;
    }
    if(type!="zxdg_toplevel_decoration_v1")return;
    auto it=negotiations.find({client,wl_resource_get_id(m->resource)});
    if(it==negotiations.end())return;
    auto top=it->second.top.lock();
    if(!top){negotiations.erase(it);return;}
    if(direction==WL_PROTOCOL_LOGGER_EVENT && m->arguments_count==1)
        it->second.server=m->arguments[0].u==2; // ZXDG_TOPLEVEL_DECORATION_V1_MODE_SERVER_SIDE
    else if(direction==WL_PROTOCOL_LOGGER_REQUEST && std::string_view(m->message->name)=="destroy")
        it->second.server=false;
    else return;
    if(auto w=top->m_window.lock();validMapped(w))attach(w);
}
std::string configure(const std::string& request) {
    std::istringstream input(request);
    std::string name;
    Options next;
    input>>name;
    if (input>>next.enabled>>next.height>>next.title>>next.opacity>>next.radius>>next.blur>>next.glass>>next.doubleClick>>next.light) {
        input>>std::ws;
        if(!input.eof() && !(input>>next.icon>>next.dim>>next.symbols))return "invalid";
        if (next.height<30 || next.height>48 || next.title<0 || next.title>2 || next.opacity<20 || next.opacity>100 || next.radius<0 || next.radius>24) return "invalid";
        if (next!=config) {
            config=next;
            for (auto& [_,weak]:bars) if(auto b=weak.lock()) b->refresh();
        }
    }
    return std::format("ok {} {} {}",bars.size(),config.enabled,config.height);
}
}
APICALL EXPORT std::string PLUGIN_API_VERSION(){return HYPRLAND_API_VERSION;}
APICALL EXPORT PLUGIN_DESCRIPTION_INFO PLUGIN_INIT(HANDLE handle) {
    if (std::string(__hyprland_api_get_hash())!=__hyprland_api_get_client_hash()) throw std::runtime_error("Terminal ABI mismatch");
    owner=handle;
    command=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:terminal",IPC::Socket1::COMMAND_MATCH_PREFIX,
        [](const IPC::Socket1::SRequest& r){return IPC::Socket1::SResponse{configure(r.command)};}});
    if (!command) throw std::runtime_error("Terminal IPC registration failed");
    std::ifstream bank(QI_ICON_MAP);
    std::string key,light,dark;
    while(std::getline(bank,key,'\t') && std::getline(bank,light,'\t') && std::getline(bank,dark))
        icons.emplace(key,std::make_pair(light,dark));
    decorationListener=wl_display_add_protocol_logger(g_pCompositor->m_wlDisplay,decorationMode,nullptr);
    classChanged=Event::bus()->m_events.window.class_.listen(attach);
    focusChanged=Event::bus()->m_events.window.active.listen([](PHLWINDOW,Desktop::eFocusReason){
        for(auto& [_,weak]:bars)if(auto b=weak.lock())b->damageEntire();
    });
    opened=Event::bus()->m_events.window.open.listen(attach);
    closed=Event::bus()->m_events.window.close.listen([](PHLWINDOW w){bars.erase(w.get());});
    fullscreen=Event::bus()->m_events.window.fullscreen.listen([](PHLWINDOW w){if(auto it=bars.find(w.get());it!=bars.end()) if(auto b=it->second.lock()) b->refresh();});
    titleChanged=Event::bus()->m_events.window.title.listen([](PHLWINDOW w){if(auto it=bars.find(w.get());it!=bars.end()) if(auto b=it->second.lock()) b->damageEntire();});
    motion=Event::bus()->m_events.input.mouse.move.listen([](Vector2D pos,Event::SCallbackInfo&){
        for(auto& [_,weak]:bars) if(auto b=weak.lock()) b->pointer(pos,false);
    });
    button=Event::bus()->m_events.input.mouse.button.listen([](IPointer::SButtonEvent e,Event::SCallbackInfo&){
        if (e.state==WL_POINTER_BUTTON_STATE_RELEASED)
            for(auto& [_,weak]:bars) if(auto b=weak.lock()) b->cancelOutside(g_pInputManager->getMouseCoordsInternal());
    });
    for(auto& w:Desktop::windowState()->windows()) attach(w);
    return {"quickintosh-terminal","Quickintosh window title bars","Quickintosh","1.0"};
}
APICALL EXPORT void PLUGIN_EXIT(){
    if(decorationListener)wl_protocol_logger_destroy(decorationListener);
    negotiations.clear();icons.clear();classChanged.reset();focusChanged.reset();
    opened.reset();closed.reset();fullscreen.reset();titleChanged.reset();motion.reset();button.reset();
    if(command) HyprlandAPI::unregisterHyprCtlCommand(owner,command);
    bars.clear();
}
