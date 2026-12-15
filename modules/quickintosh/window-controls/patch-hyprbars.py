"""Adapt the upstream plugin pinned for our exact Hyprland ABI."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);assets=sys.argv[2]
p=root/'tahoe-buttons.hpp';p.write_text(Path(sys.argv[3]).read_text().replace('@TAHOE_ASSETS@',assets))
def replace_function(s,name,body):
 a=s.index('{',s.index(name));depth=1;b=a+1
 while depth:
  depth+=(s[b]=='{')-(s[b]=='}');b+=1
 return s[:a+1]+'\n'+body+'\n'+s[b-1:]
p=root/'globals.hpp';s=p.read_text().replace('enabled, iconOnHover, buttonsOnHover;','enabled, iconOnHover, buttonsOnHover, tahoeDark;');p.write_text(s)
p=root/'main.cpp';s=p.read_text().replace('#include "globals.hpp"','#include "globals.hpp"\n#include "tahoe-buttons.hpp"')
s=s.replace('    if (true) {', '''    const auto app=window->backend().metadata().appID;
    if (app.starts_with("org.quickintosh.") || app=="org.gnome.Nautilus" || app=="quickshell") return;
    if (true) {''',1)
s=s.replace('"Whether bars are enabled", true','"Whether bars are enabled", false')
s=s.replace('    HyprlandAPI::addConfigValueV2(PHANDLE, g_pGlobalState->config.enabled);', '''    g_pGlobalState->config.tahoeDark=makeShared<Config::Values::CBoolValue>("plugin:hyprbars:tahoe_dark", "Tahoe dark artwork", true);
    HyprlandAPI::addConfigValueV2(PHANDLE, g_pGlobalState->config.tahoeDark);
    HyprlandAPI::addConfigValueV2(PHANDLE, g_pGlobalState->config.enabled);''')
s=s.replace('static void onNewWindow(PHLWINDOW window) {', r"""static int prepareCapture(lua_State* L) {
    const char* address=luaL_checkstring(L,1);
    for(const auto& window:Desktop::windowState()->windows()) {
        if(std::format("0x{:x}",reinterpret_cast<uintptr_t>(window.get()))!=address || !validMapped(window))continue;
        Config::Actions::alterZOrder("top",window);
        bool decorated=false;
        for(const auto& bar:g_pGlobalState->bars)if(bar && bar->getOwner()==window){decorated=true;break;}
        lua_newtable(L);
        lua_pushinteger(L,decorated && g_pGlobalState->config.enabled->value() && !Fullscreen::controller()->isFullscreen(window) ? g_pGlobalState->config.barHeight->value():0);lua_setfield(L,-2,"top");
        lua_pushnumber(L,window->presentation().rounding());lua_setfield(L,-2,"radius");
        return 1;
    }
    lua_pushnil(L);return 1;
}
static void onNewWindow(PHLWINDOW window) {""")
s=s.replace('#include "tahoe-buttons.hpp"','#include "tahoe-buttons.hpp"\n#include <hyprland/src/config/shared/actions/ConfigActions.hpp>\n#include <hyprland/src/managers/fullscreen/FullscreenController.hpp>')
s=s.replace('    HyprlandAPI::addLuaFunction(PHANDLE, "hyprbars", "add_button", ::newLuaButton);','    HyprlandAPI::addLuaFunction(PHANDLE, "hyprbars", "prepare_capture", ::prepareCapture);\n    HyprlandAPI::addLuaFunction(PHANDLE, "hyprbars", "add_button", ::newLuaButton);')
s=s.replace('APICALL EXPORT void PLUGIN_EXIT() {','APICALL EXPORT void PLUGIN_EXIT() {\n    qiTrafficTextures.clear();')
p.write_text(s)
p=root/'barDeco.hpp';s=p.read_text().replace('  public:', '''  public:
    std::string m_qiPendingAction;
    CBox m_qiPressedBox;
    int m_qiPressedButton=-1;''',1);p.write_text(s)
p=root/'barDeco.cpp';s=p.read_text().replace('#include "barDeco.hpp"','#include "barDeco.hpp"\n#include "tahoe-buttons.hpp"')
s=s.replace('    if (!inputIsValid())\n        return;\n\n    if (e.state', '''    if (e.state != WL_POINTER_BUTTON_STATE_PRESSED && m_bCancelledDown) { handleUpEvent(info); return; }
    if (!inputIsValid()) return;

    if (e.state''',1)
s=s.replace('void CHyprBar::handleUpEvent(Event::SCallbackInfo& info) {', '''void CHyprBar::handleUpEvent(Event::SCallbackInfo& info) {
    const auto point=cursorRelativeToBar();
    auto command=std::exchange(m_qiPendingAction, "");
    m_qiPressedButton=-1;
    if (!command.empty() && VECINRECT(point,m_qiPressedBox.x,m_qiPressedBox.y,m_qiPressedBox.x+m_qiPressedBox.w,m_qiPressedBox.y+m_qiPressedBox.h))
        Config::Supplementary::executor()->spawn(command);
    damageEntire();''')
s=replace_function(s,'bool CHyprBar::doButtonPress(','''    float offset=barPadding;int index=0;
    for (const auto& button:g_pGlobalState->buttons) {
        const auto width=assignedBoxGlobal().w;
        const double x=BUTTONSRIGHT ? width-offset-button.size : offset;
        const double y=(barHeight-button.size)/2.0;
        if(VECINRECT(COORDS,x,y,x+button.size,y+button.size)) {
            auto command=button.cmd;
            const auto address=std::format("0x{:x}",reinterpret_cast<uintptr_t>(m_pWindow.lock().get()));
            for(size_t at=command.find("@WINDOW@");at!=std::string::npos;at=command.find("@WINDOW@",at+address.size()))command.replace(at,8,address);
            m_qiPendingAction=std::move(command);m_qiPressedBox={x,y,button.size,button.size};m_qiPressedButton=index;
            damageEntire();return true;
        }
        offset+=barButtonPadding+button.size;++index;
    }
    return false;''')
s=replace_function(s,'void CHyprBar::renderBarButtons(','''    const auto padding=g_pGlobalState->config.barPadding->value();
    const auto gap=g_pGlobalState->config.barButtonPadding->value();
    const auto point=cursorRelativeToBar();
    const bool right=g_pGlobalState->config.barButtonsAlignment->value()!="left";
    const auto count=getVisibleButtonCount(gap,padding,{barBox->w,barBox->h},scale);
    const double groupWidth=count ? count*13+(count-1)*gap : 0;
    const double left=right ? assignedBoxGlobal().w-padding-groupWidth : padding;
    const bool hover=VECINRECT(point,left,0,left+groupWidth,g_pGlobalState->config.barHeight->value());
    double offset=padding;
    for(size_t i=0;i<count;++i) {
        const auto& button=g_pGlobalState->buttons[i];
        std::string kind=button.icon;
        if(kind=="maximize" && Fullscreen::controller()->isFullscreen(m_pWindow.lock()))kind="restore";
        const std::string state=m_qiPressedButton==static_cast<int>(i) ? "-active" : !m_bWindowHasFocus ? (hover ? "-backdrop-hover":"-backdrop") : hover ? "-hover":"";
        const auto texture=qiTrafficTexture(kind,state,g_pGlobalState->config.tahoeDark->value());
        CBox box={barBox->x+(right ? barBox->w-(offset+button.size)*scale : offset*scale),barBox->y+(barBox->h-button.size*scale)/2,button.size*scale,button.size*scale};
        box.round();
        if(texture)g_pHyprOpenGL->renderTexture(ctx,texture,box,{.a=a});
        offset+=gap+button.size;
    }''')
s=replace_function(s,'void CHyprBar::renderBarButtonsText(','    // Tahoe PNGs include their own symbols and every visual state.')
p.write_text(s)
