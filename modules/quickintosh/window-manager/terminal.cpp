// A reserved decoration follows its window through layout, damage and workspace
// transforms. Terminals always have one, with their own appearance settings; any other
// application only after "Show Title Bar" was chosen for it in the Dock. The same
// plugin keeps a dragged window from slipping under the menu bar and takes the Liquid
// Glass off the applications that were chosen for it in the Dock.
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/Compositor.hpp>
#include <hyprland/src/desktop/state/FocusState.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/window/WindowBackend.hpp>
#include <hyprland/src/desktop/rule/windowRule/WindowRuleApplicator.hpp>
#include <hyprland/src/desktop/view/window/WindowPresentation.hpp>
#include <hyprland/src/event/EventBus.hpp>
#include <hyprland/src/ipc/s1/S1.hpp>
#include <hyprland/src/layout/LayoutManager.hpp>
#include <hyprland/src/layout/supplementary/DragController.hpp>
#include <hyprland/src/layout/space/Space.hpp>
#include <hyprland/src/layout/target/WindowTarget.hpp>
#include <hyprland/src/managers/fullscreen/FullscreenController.hpp>
#include <hyprland/src/managers/input/InputManager.hpp>
#include <hyprland/src/render/decorations/IHyprWindowDecoration.hpp>
#include <hyprland/src/render/pass/TexPassElement.hpp>
#include <hyprland/src/desktop/view/window/WindowEffectsController.hpp>
#include <hyprland/src/render/Renderer.hpp>
#include <hyprland/src/render/Texture.hpp>
#include <hyprland/src/output/Monitor.hpp>
#include <hyprland/src/state/MonitorState.hpp>
#include <hyprland/src/workspace/HLWorkspace.hpp>
#include <pango/pangocairo.h>
#include <algorithm>
#include <sstream>
#include <chrono>
#include <unordered_set>

namespace {
using namespace Render;
using namespace std::chrono;
struct Options {
    bool enabled = true;
    int height = 30, title = 1, opacity = 20, radius = 13;
    bool blur = true, glass = true, doubleClick = true, light = false;
    bool operator==(const Options&) const = default;
} config;
constexpr int APP_HEIGHT = 30;
// The tint of an application's bar over glass or blur: the title has to stay readable on any wallpaper.
constexpr double APP_TINT_DARK = .4, APP_TINT_LIGHT = .6;
// What may lie under the title bars of other applications.
struct Material {
    bool glass = true, blur = true;
    bool operator==(const Material&) const = default;
} material;
enum class Backdrop { NONE, BLUR, GLASS };
// Read by HyprGlass (hyprglass-opaque-title.patch): this title lets the glass below show through.
constexpr uint64_t TITLE_SHOWS_GLASS = 1ULL << 32;
HANDLE owner;
SP<IPC::Socket1::SCommand> command, appCommand, glassCommand, dragCommand;
CHyprSignalListener opened, placed, closed, fullscreen, titleChanged, classChanged, motion, button, dragged;
// Window classes that were given a title bar in the Dock.
std::unordered_set<std::string> apps;
// Window classes that were taken their Liquid Glass there, and the windows that were told so.
std::unordered_set<std::string> plainApps;
std::unordered_set<Desktop::View::CWindow*> plain;
bool belowMenuBar = false;
class Title;
std::unordered_map<void*, WP<Title>> bars;

// Terminals that leave their decoration to the compositor. They always have a title bar,
// with the settings of the terminal's. A missing title is not evidence of missing controls.
bool isTerminal(const std::string& app) {
    static const std::unordered_set<std::string> names{"kitty","Alacritty","foot","footclient","org.wezfurlong.wezterm","org.kde.konsole"};
    return names.contains(app);
}
auto mode(PHLWINDOW w) { return Fullscreen::controller()->getFullscreenModes(w).internal; }
// The highest place of a window's outer frame: below the menu bar, or the edge of
// the screen where the bar is hidden.
double topLimit(PHLMONITOR m) { return m->m_position.y+m->m_reservedArea.top(); }
bool resizable(PHLWINDOW w) {
    const auto low=w->layoutTarget()->minSize(), high=w->layoutTarget()->maxSize();
    return !low || !high || high->y<=1 || low->y!=high->y;
}
double leastHeight(PHLWINDOW w) {
    return std::max(double(MIN_WINDOW_SIZE),w->layoutTarget()->minSize().value_or(Vector2D{}).y);
}
// HyprGlass draws below the window and takes Hyprland's own blur away, which would cover it.
bool hasGlass(PHLWINDOW w) {
    const auto& rules=w->m_ruleApplicator;
    return rules && rules->noBlur().valueOrDefault() && rules->noBlur().getPriority()==Desktop::Types::PRIORITY_SET_PROP &&
        std::ranges::any_of(w->presentation().decorations(),[](const auto& d){return d->getDisplayName()=="HyprGlass";});
}
class Title final : public IHyprWindowDecoration {
    CBox assigned;
    SP<ITexture> texture;
    std::string key;
    steady_clock::time_point lastPress{};
    Vector2D lastPoint;
    int hover = -1, pressed = -1;
    const bool terminal;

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
    // Without glass or blur below, a tint would leave the title unreadable: the plate is solid then.
    Backdrop backdrop(PHLWINDOW w, const SWindowRenderPresentation& presentation) const {
        const bool glass=hasGlass(w);
        if (material.glass && glass) return Backdrop::GLASS;
        return material.blur && (glass || w->shouldBlur(presentation)) ? Backdrop::BLUR : Backdrop::NONE;
    }
    void paint(PHLWINDOW w, int width, int height, double scale, double opacity) {
        const bool active = Desktop::focusState()->isWindowActive(w);
        const bool zoomed = mode(w)==Fullscreen::FSMODE_MAXIMIZED;
        const auto& title = w->metadata().title();
        const std::string text = w->metadata().appID()!="kitty" ? title.empty() ? w->metadata().appID() : title :
            config.title==2 ? "" : config.title==1 && !title.empty() ? title : "Kitty";
        // An application's own corners follow the window; a terminal's are a setting.
        const double corner = terminal ? config.radius : w->presentation().rounding();
        auto next=std::format("{}:{}:{}:{}:{}:{}:{}:{}:{}:{}:{}",width,height,scale,active,zoomed,hover,pressed,config.light,corner,opacity,text);
        if (key==next && texture) return;
        key=next;
        auto surface=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,width,height);
        auto cr=cairo_create(surface);
        cairo_scale(cr,scale,scale);
        const double mid=height/scale/2;
        // One texture keeps the background and controls in the same local
        // space even when the compositor redirects the window into a smaller
        // animation framebuffer. A monitor-space clip would cut the plate.
        const double r=std::min({corner,mid,width/scale/2});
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
        const double base=terminal ? config.light ? 1. : (active ? .135 : .165) : config.light ? (active ? .965 : .93) : (active ? .175 : .145);
        cairo_set_source_rgba(cr,base,base,config.light ? base : base+.012,opacity);
        cairo_paint(cr);
        if (!terminal && opacity==1.) {
            const double line=config.light ? 0. : 1.;
            cairo_set_source_rgba(cr,line,line,line,.1);
            cairo_rectangle(cr,0,2*mid-1/scale,width/scale,1/scale);
            cairo_fill(cr);
        }
        cairo_restore(cr);
        for (int i=0;i<3;i++) {
            const auto kind=!active && hover<0?"close-backdrop":i==0?"close":i==1?"minimize":zoomed?"restore":"maximize";
            const auto state=pressed==i && hover==i?"-active":hover>=0?"-hover":"";
            auto path=std::format(QI_LIGHTS "/titlebutton-{}{}-dark@2.png",kind,state);
            auto icon=cairo_image_surface_create_from_png(path.c_str());
            if (cairo_surface_status(icon)==CAIRO_STATUS_SUCCESS) {
                cairo_save(cr);
                cairo_translate(cr,18+20*i-6,mid-6);
                cairo_scale(cr,12./cairo_image_surface_get_width(icon),12./cairo_image_surface_get_height(icon));
                cairo_set_source_surface(cr,icon,0,0);
                cairo_paint_with_alpha(cr,active || hover>=0 ? 1:.72);
                cairo_restore(cr);
            }
            cairo_surface_destroy(icon);
        }
        // Terminals: a folder and the title beside the controls. Others: centred, as on macOS.
        const double inset=terminal ? 96 : 80, room=width/scale-(terminal ? 108 : 160);
        if (!text.empty() && room>24) {
            if (terminal) {
                auto folder=cairo_image_surface_create_from_png(QI_FOLDER);
                if (cairo_surface_status(folder)==CAIRO_STATUS_SUCCESS) {
                    cairo_set_source_surface(cr,folder,76,mid-8);
                    cairo_paint_with_alpha(cr,active ? 1:.78);
                }
                cairo_surface_destroy(folder);
            }
            auto layout=pango_cairo_create_layout(cr);
            auto font=pango_font_description_from_string("SF Pro Text Medium 13px");
            pango_layout_set_font_description(layout,font);
            pango_layout_set_single_paragraph_mode(layout,true);
            pango_layout_set_text(layout,text.c_str(),-1);
            pango_layout_set_width(layout,int(room)*PANGO_SCALE);
            pango_layout_set_ellipsize(layout,PANGO_ELLIPSIZE_END);
            pango_layout_set_alignment(layout,terminal ? PANGO_ALIGN_LEFT : PANGO_ALIGN_CENTER);
            int h;
            pango_layout_get_pixel_size(layout,nullptr,&h);
            cairo_move_to(cr,inset,std::round((mid-h/2.)*scale)/scale);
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
    explicit Title(PHLWINDOW w):IHyprWindowDecoration(w),terminal(isTerminal(w->metadata().appID())) {}
    bool forTerminal() const { return terminal; }
    bool showsGlass() const { return terminal ? config.glass : material.glass; }
    bool visible() {
        auto w=owningWindow();
        return (!terminal || config.enabled) && validMapped(w) && mode(w)!=Fullscreen::FSMODE_FULLSCREEN;
    }
    SDecorationPositioningInfo getPositioningInfo() override {
        SDecorationPositioningInfo info;
        info.policy=DECORATION_POSITION_STICKY;
        info.edges=DECORATION_EDGE_TOP;
        info.reserved=true;
        info.desiredExtents={{0.,visible()?double(terminal ? config.height : APP_HEIGHT):0.},{0,0}};
        return info;
    }
    void onPositioningReply(const SDecorationPositioningReply& r) override { assigned=r.assignedGeometry; }
    eDecorationType getDecorationType() override { return DECORATION_CUSTOM; }
    eDecorationLayer getDecorationLayer() override { return DECORATION_LAYER_OVER; }
    uint64_t getDecorationFlags() override { return DECORATION_ALLOWS_MOUSE_INPUT|DECORATION_PART_OF_MAIN_WINDOW|(showsGlass() ? TITLE_SHOWS_GLASS : 0); }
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
        if ((!terminal || config.doubleClick) && now-lastPress<milliseconds(350) && (point-lastPoint).size()<5) {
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
        const auto under=terminal ? Backdrop::NONE : backdrop(w,presentation);
        paint(w,int(rect.w),int(rect.h),mon->m_scale,terminal ? config.opacity/100. : under==Backdrop::NONE ? 1. : config.light ? APP_TINT_LIGHT : APP_TINT_DARK);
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
        fg.blur=(terminal ? config.blur && (!config.glass || w->shouldBlur(presentation)) : under==Backdrop::BLUR) && !w->effects().hasActiveTransformers();
        fg.blurA=alpha;
        fg.blurOwner=w;
        g_pHyprRenderer->addPassElement(ctx,makeUnique<CTexPassElement>(fg));
    }
};
void add(PHLWINDOW w) {
    auto bar=makeShared<Title>(w);
    bars[w.get()]=bar;
    if (!HyprlandAPI::addWindowDecoration(owner,w,std::move(bar))) bars.erase(w.get());
}
void attach(PHLWINDOW w) {
    if (!validMapped(w) || bars.contains(w.get())) return;
    if (isTerminal(w->metadata().appID())) {
        if (w->backend().parent()) return;
    } else {
        if (!apps.contains(w->metadata().appID())) return;
        // X11 menus, tooltips and splash screens carry their application's class too.
        const auto traits=w->backend().traits();
        if (traits.overrideRedirect || traits.suggestsNoBorder) return;
    }
    add(w);
}
Title* barOf(PHLWINDOW w) {
    const auto it=bars.find(w.get());
    return it==bars.end() ? nullptr : it->second.lock().get();
}
bool freelyPlaced(PHLWINDOW w) { return validMapped(w) && w->isFloating() && mode(w)==Fullscreen::FSMODE_NONE && w->layoutTarget(); }
// The frame of a floating window stays where it is: the bar takes its height from
// the content and gives it back. `delta` is positive when a bar appears.
// A window that fills the screen makes room at once, and its restored frame later.
std::unordered_map<Desktop::View::CWindow*,double> owed;
void exchange(PHLWINDOW w, double delta) {
    if (w->isFloating() && mode(w)!=Fullscreen::FSMODE_NONE) {
        if ((owed[w.get()]+=delta)==0) owed.erase(w.get());
        if (mode(w)!=Fullscreen::FSMODE_MAXIMIZED || !w->m_workspace || !w->m_workspace->space()) return;
        auto& queued=Fullscreen::controller()->m_windowPosSettingQueued;
        queued=true;
        w->layoutTarget()->setPositionGlobal(w->m_workspace->space()->workArea(true));
        queued=false;
        return;
    }
    if (!freelyPlaced(w) || !resizable(w)) return;
    auto box=w->layoutTarget()->position();
    if (box.h-delta<leastHeight(w)) return;
    const auto high=w->layoutTarget()->maxSize();
    if (high && high->y>1 && box.h-delta>high->y) return;
    box.y+=delta;
    box.h-=delta;
    g_layoutManager->setTargetGeom(box,w->layoutTarget());
}
// A new window is placed by its content, which can leave the bar out of reach.
void reveal(PHLWINDOW w) {
    const auto bar=barOf(w);
    if (!bar || bar->forTerminal() || !freelyPlaced(w)) return;
    const auto monitor=w->m_monitor.lock();
    if (!monitor) return;
    auto box=w->layoutTarget()->position();
    const double top=topLimit(monitor)+w->getFullWindowReservedArea().topLeft.y;
    if (box.y>=top) return;
    const double bottom=monitor->m_position.y+monitor->m_size.y-monitor->m_reservedArea.bottom();
    box.y=top;
    if (box.y+box.h>bottom && resizable(w)) box.h=std::max(leastHeight(w),bottom-top);
    g_layoutManager->setTargetGeom(box,w->layoutTarget());
}
void settleRestored(PHLWINDOW w) {
    const auto it=owed.find(w.get());
    if (it==owed.end() || !freelyPlaced(w)) return;
    const double delta=it->second;
    owed.erase(it);
    exchange(w,delta);
    if (delta>0) reveal(w);
}
// Bring one window in line with the chosen applications.
void settle(PHLWINDOW w) {
    if (!validMapped(w)) return;
    const auto bar=barOf(w);
    if (bar && bar->forTerminal()) return;
    if (!bar) {
        attach(w);
        if (barOf(w)) { exchange(w,APP_HEIGHT); reveal(w); }
    } else if (!apps.contains(w->metadata().appID())) {
        bar->damageEntire();
        bars.erase(w.get());
        HyprlandAPI::removeWindowDecoration(owner,bar);
        exchange(w,-APP_HEIGHT);
    }
}
// HyprGlass leaves out a window with this tag. A rule's tag of the same name is another one
// ("…*"), so a choice in Settings stays as it is; and a tag set here survives a reload.
void settleGlass(PHLWINDOW w) {
    constexpr auto TAG="hyprglass_disabled";
    if (!validMapped(w)) return;
    auto& tags=w->m_ruleApplicator->m_tagKeeper;
    if (plainApps.contains(w->metadata().appID())) {
        if (!tags.applyTag(std::format("+{}",TAG))) return;
        plain.insert(w.get());
    } else {
        if (!plain.erase(w.get())) return;
        tags.applyTag(std::format("-{}",TAG));
    }
    w->m_ruleApplicator->propertiesChanged(Desktop::Rule::RULE_PROP_TAG);
}
// Classes arrive percent-encoded: X11 allows spaces in them.
std::string decode(const std::string& word) {
    std::string out;
    for (size_t i=0;i<word.size();i++) {
        if (word[i]=='%' && i+2<word.size() && std::isxdigit((unsigned char)word[i+1]) && std::isxdigit((unsigned char)word[i+2])) {
            out+=char(std::stoi(word.substr(i+1,2),nullptr,16));
            i+=2;
        } else out+=word[i];
    }
    return out;
}
// Replaces a list of classes and brings the open windows in line with it.
void choose(std::istringstream& input, std::unordered_set<std::string>& classes, void (*bringInLine)(PHLWINDOW)) {
    std::unordered_set<std::string> next;
    for (std::string word;input>>word;) next.insert(decode(word));
    if (next==classes) return;
    classes=std::move(next);
    // Attaching and detaching bars move windows, which can change the list walked here.
    const auto windows=Desktop::windowState()->windows();
    for (const auto& w:windows) bringInLine(w);
}
// "quickintosh:titlebars set CLASS…" replaces the whole list, "quickintosh:titlebars material
// GLASS BLUR" says what may show through the bars; without these values they only report.
std::string configureApps(const std::string& request) {
    std::istringstream input(request);
    std::string word;
    input>>word;
    if (input>>word) {
        if (word=="material") {
            Material next=material;
            if (!(input>>std::ws).eof() && !(input>>next.glass>>next.blur)) return "invalid";
            if (next!=material) {
                material=next;
                for (auto& [_,weak]:bars) if (auto b=weak.lock(); b && !b->forTerminal()) b->refresh();
            }
            return std::format("ok {} {}",int(material.glass),int(material.blur));
        }
        if (word!="set") return "invalid";
        choose(input,apps,settle);
    }
    const auto shown=std::ranges::count_if(bars,[](const auto& entry){const auto b=entry.second.lock();return b && !b->forTerminal();});
    return std::format("ok {} {}",apps.size(),shown);
}
// "quickintosh:without-glass set CLASS…" replaces the list, without "set" it only reports.
std::string configureGlass(const std::string& request) {
    std::istringstream input(request);
    std::string word;
    input>>word;
    if (input>>word) {
        if (word!="set") return "invalid";
        choose(input,plainApps,settleGlass);
    }
    return std::format("ok {} {}",plainApps.size(),plain.size());
}
std::string configureDrag(const std::string& request) {
    std::istringstream input(request);
    std::string word;
    input>>word;
    if (input>>word) {
        if (word!="0" && word!="1") return "invalid";
        belowMenuBar=word=="1";
    }
    return std::format("ok {}",int(belowMenuBar));
}
// An application has to know that its window is maximized, or its own button asks for the
// same thing again instead of restoring. Hyprland leaves two gaps: X11 windows are never
// told, and a window maximized from outside (menu, shortcut) keeps a client state that
// makes Hyprland ignore the application's request to restore.
void tellClient(PHLWINDOW w) {
    if (!validMapped(w)) return;
    const auto modes=Fullscreen::controller()->getFullscreenModes(w);
    // Fullscreen covers a maximized window and returns to it: nothing changes for the client.
    if (modes.internal==Fullscreen::FSMODE_FULLSCREEN) return;
    const bool maximized=modes.internal==Fullscreen::FSMODE_MAXIMIZED;
    if (maximized && modes.client==Fullscreen::FSMODE_NONE)
        Fullscreen::controller()->setFullscreenMode(w,std::nullopt,Fullscreen::FSMODE_MAXIMIZED);
    w->backend().setMaximized(maximized);
}
// Runs after Hyprland has placed the dragged window and before anything is drawn.
void limitDrag() {
    if (!belowMenuBar) return;
    const auto& drag=g_layoutManager->dragController();
    const auto target=drag->target();
    const auto w=target ? target->window() : nullptr;
    // A tiled window only leaves its place for the duration of the drag.
    if (!w || drag->draggingTiled() || !target->floating() || !freelyPlaced(w)) return;
    // The screen under the pointer decides, so a window can still be taken to one above.
    const auto monitor=State::monitorState()->query().vec(g_pInputManager->getMouseCoordsInternal()).run();
    if (!monitor) return;
    auto box=target->position();
    const double top=topLimit(monitor)+w->getFullWindowReservedArea().topLeft.y;
    if (box.y>=top) return;
    const auto screen=[](const CBox& b) {
        const auto m=State::monitorState()->query().vec(b.middle()).run();
        return m && m->logicalBox().containsPoint(b.middle()) ? m : nullptr;
    };
    const auto home=screen(box);
    if (home && home!=monitor && home->m_position.y<monitor->m_position.y) return;
    if (drag->mode()==MBIND_MOVE) box.y=top;
    else {
        // The upper edge stops; the lower one stays where it is.
        if (drag->mode()==MBIND_RESIZE_FORCE_RATIO || w->m_ruleApplicator->keepAspectRatio().valueOrDefault()) return;
        box.h=std::max(leastHeight(w),box.y+box.h-top);
        box.y=top;
    }
    target->setPositionGlobal(box);
    target->warpPositionSize();
    // The step that was just taken back must not leave a trail.
    w->effects().resetMotionBlur();
    const auto now=screen(box);
    if (now && now!=home && now->m_activeWorkspace)
        target->assignToSpace((now->m_activeSpecialWorkspace ? now->m_activeSpecialWorkspace : now->m_activeWorkspace)->space());
}
std::string configure(const std::string& request) {
    std::istringstream input(request);
    std::string name;
    Options next;
    input>>name;
    if (input>>next.enabled>>next.height>>next.title>>next.opacity>>next.radius>>next.blur>>next.glass>>next.doubleClick>>next.light) {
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
    appCommand=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:titlebars",IPC::Socket1::COMMAND_MATCH_PREFIX,
        [](const IPC::Socket1::SRequest& r){return IPC::Socket1::SResponse{configureApps(r.command)};}});
    glassCommand=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:without-glass",IPC::Socket1::COMMAND_MATCH_PREFIX,
        [](const IPC::Socket1::SRequest& r){return IPC::Socket1::SResponse{configureGlass(r.command)};}});
    dragCommand=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:below-menubar",IPC::Socket1::COMMAND_MATCH_PREFIX,
        [](const IPC::Socket1::SRequest& r){return IPC::Socket1::SResponse{configureDrag(r.command)};}});
    if (!command || !appCommand || !glassCommand || !dragCommand) throw std::runtime_error("Terminal IPC registration failed");
    opened=Event::bus()->m_events.window.open.listen([](PHLWINDOW w){attach(w);settleGlass(w);});
    placed=Event::bus()->m_events.window.openLate.listen(reveal);
    classChanged=Event::bus()->m_events.window.class_.listen([](PHLWINDOW w){settle(w);settleGlass(w);});
    dragged=g_layoutManager->dragController()->m_events.motion.listen(limitDrag);
    closed=Event::bus()->m_events.window.close.listen([](PHLWINDOW w){bars.erase(w.get());owed.erase(w.get());plain.erase(w.get());});
    fullscreen=Event::bus()->m_events.window.fullscreen.listen([](PHLWINDOW w){tellClient(w);settleRestored(w);if(auto it=bars.find(w.get());it!=bars.end()) if(auto b=it->second.lock()) b->refresh();});
    titleChanged=Event::bus()->m_events.window.title.listen([](PHLWINDOW w){if(auto it=bars.find(w.get());it!=bars.end()) if(auto b=it->second.lock()) b->damageEntire();});
    motion=Event::bus()->m_events.input.mouse.move.listen([](Vector2D pos,Event::SCallbackInfo&){
        for(auto& [_,weak]:bars) if(auto b=weak.lock()) b->pointer(pos,false);
    });
    button=Event::bus()->m_events.input.mouse.button.listen([](IPointer::SButtonEvent e,Event::SCallbackInfo&){
        if (e.state==WL_POINTER_BUTTON_STATE_RELEASED)
            for(auto& [_,weak]:bars) if(auto b=weak.lock()) b->cancelOutside(g_pInputManager->getMouseCoordsInternal());
    });
    for(auto& w:Desktop::windowState()->windows()) { attach(w); tellClient(w); }
    return {"quickintosh-terminal","Window title bars and maximize state","Quickintosh","1.3"};
}
APICALL EXPORT void PLUGIN_EXIT(){
    dragged.reset();classChanged.reset();placed.reset();opened.reset();closed.reset();fullscreen.reset();titleChanged.reset();motion.reset();button.reset();
    for(auto* c:{&command,&appCommand,&glassCommand,&dragCommand}) if(*c) {HyprlandAPI::unregisterHyprCtlCommand(owner,*c);c->reset();}
    bars.clear();
    plainApps.clear();
    for(const auto& w:Desktop::windowState()->windows()) settleGlass(w);
}
