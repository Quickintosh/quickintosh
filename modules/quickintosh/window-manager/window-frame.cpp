// Capture metadata only. No titlebars, input handlers, decoration or render hooks.
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/ipc/s1/S1.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/state/FocusState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/window/WindowPresentation.hpp>
#include <hyprland/src/render/decorations/CHyprDropShadowDecoration.hpp>
#include <hyprland/src/config/shared/actions/ConfigActions.hpp>
#include <hyprland/src/config/ConfigValue.hpp>
#include <hyprland/src/config/shared/complex/ComplexDataTypes.hpp>
#include <hyprland/src/output/Monitor.hpp>
#include <format>
#include <algorithm>
#include <cmath>
#include <stdexcept>
namespace {
HANDLE owner;
SP<IPC::Socket1::SCommand> command;
std::string frame(const IPC::Socket1::SRequest& request) {
 const std::string prefix="quickintosh:window-frame ";
 if(!request.command.starts_with(prefix))return "{}";
 const auto address=request.command.substr(prefix.size());
 for(const auto& w:Desktop::windowState()->windows()) {
  if(std::format("0x{:x}",reinterpret_cast<uintptr_t>(w.get()))!=address || !validMapped(w))continue;
  const auto mon=w->m_monitor.lock();if(!mon || !w->m_workspace || !w->m_workspace->visible() || w->isHidden())return "{}";
  Config::Actions::alterZOrder("top",w);
  const auto pos=w->position(Desktop::View::IGeometric::GEOMETRIC_CURRENT),size=w->size(Desktop::View::IGeometric::GEOMETRIC_CURRENT);
  static const CConfigValue<Config::INTEGER> range("decoration:shadow:range"),power("decoration:shadow:render_power");
  static const CConfigValue<Config::VEC2> offset("decoration:shadow:offset");
  static const CConfigValue<Config::IComplexConfigValue> color("decoration:shadow:color"),inactive("decoration:shadow:color_inactive");
  auto* gradient=static_cast<Config::CGradientValueData*>(color.ptr());
  if(Desktop::focusState()->window()!=w && inactive.good()){
   auto* candidate=static_cast<Config::CGradientValueData*>(inactive.ptr());
   if(candidate && !candidate->m_colors.empty() && candidate->m_colors[0].a>0)gradient=candidate;
  }
  const auto tint=gradient && !gradient->m_colors.empty()?gradient->m_colors[0]:CHyprColor(0x80000000);
  const auto deco=w->presentation().decoration(DECORATION_SHADOW);
  const bool shadow=deco && static_cast<CHyprDropShadowDecoration*>(deco.get())->canRender(mon);
  const auto off=*offset;
  if(!std::isfinite(off.x) || !std::isfinite(off.y) || std::abs(off.x)>512 || std::abs(off.y)>512)return "{}";
  return std::format(R"({{"address":"{}","pid":{},"at":[{},{}],"size":[{},{}],"monitor":{},"quickintoshFrame":{{"radius":{},"shadowRange":{},"shadowPower":{},"shadowOffset":[{},{}],"shadowColor":[{},{},{},{}]}}}})",
   address,w->backend().pid(),pos.x,pos.y,size.x,size.y,w->monitorID(),w->presentation().rounding(),shadow?std::clamp<int64_t>(*range,0,128):0,std::clamp<int64_t>(*power,1,6),off.x,off.y,tint.r,tint.g,tint.b,tint.a);
 }
 return "{}";
}
}
APICALL EXPORT std::string PLUGIN_API_VERSION(){return HYPRLAND_API_VERSION;}
APICALL EXPORT PLUGIN_DESCRIPTION_INFO PLUGIN_INIT(HANDLE handle){
 if(std::string(__hyprland_api_get_hash())!=__hyprland_api_get_client_hash())throw std::runtime_error("Window frame ABI mismatch");
 owner=handle;
 command=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:window-frame",IPC::Socket1::COMMAND_MATCH_PREFIX,[](const IPC::Socket1::SRequest& request){return IPC::Socket1::SResponse{frame(request)};}});
 return {"quickintosh-window-frames","Composited animation frame metadata","Quickintosh","1.1"};
}
APICALL EXPORT void PLUGIN_EXIT(){if(command)HyprlandAPI::unregisterHyprCtlCommand(owner,command);command.reset();}
