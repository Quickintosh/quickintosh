// Order the native Quick Look client above Downloads without masking either surface.
#include <hyprland/src/plugins/PluginAPI.hpp>
#include <hyprland/src/render/Renderer.hpp>
#include <hyprland/src/render/Context.hpp>
#include <hyprland/src/render/scene/SceneSelection.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/view/LayerSurface.hpp>
#include <hyprland/src/output/Monitor.hpp>
#include <hyprland/src/desktop/state/Fadeout.hpp>
// Only the snapshot plane is changed; the strict compositor ABI gate precedes use.
#define private public
#include <hyprland/src/desktop/state/WindowFadeout.hpp>
#undef private
#include <hyprland/src/ipc/s1/S1.hpp>
#include <hyprland/src/event/EventBus.hpp>
#include <optional>
#include <stdexcept>
namespace {
CFunctionHook *windowHook=nullptr,*fadeoutsHook=nullptr,*snapshotHook=nullptr;
HANDLE pluginHandle;
SP<IPC::Socket1::SCommand> command;
CHyprSignalListener frameEnd;
uint64_t draws=0,snapshots=0;
using Snapshot=SP<Desktop::CWindowFadeout>(*)(PHLWINDOW,SP<Render::IFramebuffer>,float,SP<Render::IFramebuffer>);
using WindowDraw=void(*)(Render::IHyprRenderer*,Render::CRenderContext&,PHLWINDOW,PHLMONITOR,const Render::SWindowRenderPresentation&,const Time::steady_tp&,bool,Render::eRenderPassMode,bool,bool);
using FadeoutsDraw=void(*)(Render::IHyprRenderer*,Render::CRenderContext&,PHLMONITOR,Desktop::eFadeoutPlane,PHLWORKSPACE,Render::eSceneMode);
struct Pending {
 Render::CRenderContext *context;
 PHLWINDOW window;
 PHLMONITOR monitor;
 Render::SWindowRenderPresentation presentation;
 Time::steady_tp time;
 bool decorate;
 Render::eRenderPassMode pass;
 bool ignorePosition;
};
std::optional<Pending> pending;
bool isPreview(PHLWINDOW window){return window && window->metadata().title().starts_with("Quickintosh Quick Look");}
bool hasDownloads(PHLMONITOR monitor){
 if(!monitor)return false;
 for(const auto& ref:monitor->m_layerSurfaceLayers[2]){
  const auto layer=ref.lock();
  if(layer && layer->mapped() && layer->m_namespace=="quickintosh:dock-stack")return true;
 }
 return false;
}
SP<Desktop::CWindowFadeout> snapshot(PHLWINDOW window,SP<Render::IFramebuffer> fb,float alpha,SP<Render::IFramebuffer> workspaceFB){
 auto result=reinterpret_cast<Snapshot>(snapshotHook->m_original)(window,fb,alpha,workspaceFB);
 if(result && isPreview(window) && hasDownloads(window->m_monitor.lock())){
  // Downloads returns to Overlay at unmap. Keep the native exit snapshot above it.
  result->m_plane=Desktop::FADEOUT_PLANE_LAYER_OVERLAY;
  ++snapshots;
 }
 return result;
}
void windowDraw(Render::IHyprRenderer* renderer,Render::CRenderContext& ctx,PHLWINDOW window,PHLMONITOR monitor,const Render::SWindowRenderPresentation& presentation,const Time::steady_tp& time,bool decorate,Render::eRenderPassMode pass,bool ignorePosition,bool standalone){
 if(!standalone && !presentation.workspaceScene && !ctx.m_renderingSnapshot && isPreview(window) && window->mapped() && hasDownloads(monitor)){
  pending=Pending{&ctx,window,monitor,presentation,time,decorate,pass,ignorePosition};
  return;
 }
 reinterpret_cast<WindowDraw>(windowHook->m_original)(renderer,ctx,window,monitor,presentation,time,decorate,pass,ignorePosition,standalone);
}
void fadeoutsDraw(Render::IHyprRenderer* renderer,Render::CRenderContext& ctx,PHLMONITOR monitor,Desktop::eFadeoutPlane plane,PHLWORKSPACE workspace,Render::eSceneMode mode){
 reinterpret_cast<FadeoutsDraw>(fadeoutsHook->m_original)(renderer,ctx,monitor,plane,workspace,mode);
 // The compositor calls this boundary after all Top layers, before Overlay.
 // Avoid renderLayer: hyprglass already owns that hook for its native material.
 if(plane!=Desktop::FADEOUT_PLANE_LAYER_TOP || mode!=Render::eSceneMode::MONITOR || !pending || pending->context!=&ctx || pending->monitor!=monitor)return;
 const auto draw=*pending;
 pending.reset();
 if(draw.window->mapped()){
  ++draws;
  reinterpret_cast<WindowDraw>(windowHook->m_original)(renderer,ctx,draw.window,monitor,draw.presentation,draw.time,draw.decorate,draw.pass,draw.ignorePosition,false);
 }
}
// Cooperate with hyprimate's existing hooks by chaining their public original
// callback. Never patch its machine code or install a competing jump.
template<class Tag,typename Tag::type Member>struct Access{friend typename Tag::type field(Tag){return Member;}};
struct Hooks{using type=std::vector<UP<CFunctionHook>> CHookSystem::*;friend type field(Hooks);};
struct Source{using type=void* CFunctionHook::*;friend type field(Source);};
struct Active{using type=bool CFunctionHook::*;friend type field(Active);};
template struct Access<Hooks,&CHookSystem::m_hooks>;
template struct Access<Source,&CFunctionHook::m_source>;
template struct Access<Active,&CFunctionHook::m_active>;
struct Chain{CFunctionHook* owner;void* previous;void* callback;};
std::vector<Chain> chains;
bool install(CFunctionHook*& hook,HANDLE handle,void* address,void* callback){
 CFunctionHook* owner=nullptr;
 for(const auto& candidate:g_pFunctionHookSystem.get()->*field(Hooks{}))
  if(candidate.get()->*field(Active{}) && candidate.get()->*field(Source{})==address){owner=candidate.get();break;}
 hook=HyprlandAPI::createFunctionHook(handle,address,callback);
 if(!hook)return false;
 if(!owner)return hook->hook();
 hook->m_original=owner->m_original;
 chains.push_back({owner,owner->m_original,callback});
 owner->m_original=callback;
 return true;
}
void unhook(){
 frameEnd.reset();pending.reset();
 for(auto it=chains.rbegin();it!=chains.rend();++it){
  for(const auto& current:g_pFunctionHookSystem.get()->*field(Hooks{}))
   if(current.get()==it->owner && current->m_original==it->callback){current->m_original=it->previous;break;}
 }
 chains.clear();
 if(snapshotHook)snapshotHook->unhook();
 if(fadeoutsHook)fadeoutsHook->unhook();
 if(windowHook)windowHook->unhook();
}
}
APICALL EXPORT std::string PLUGIN_API_VERSION(){return HYPRLAND_API_VERSION;}
APICALL EXPORT PLUGIN_DESCRIPTION_INFO PLUGIN_INIT(HANDLE handle){
 if(std::string(__hyprland_api_get_hash())!=__hyprland_api_get_client_hash())throw std::runtime_error("Quick Look order ABI mismatch");
 pluginHandle=handle;
 const auto captures=HyprlandAPI::findFunctionsByName(handle,"CWindowFadeout6create");
 const auto windows=HyprlandAPI::findFunctionsByName(handle,"IHyprRenderer12renderWindow");
 const auto fadeouts=HyprlandAPI::findFunctionsByName(handle,"IHyprRenderer14renderFadeouts");
 void* fadeoutsAddress=nullptr;
 for(const auto& match:fadeouts)if(match.demangled.contains("Render::eSceneMode"))fadeoutsAddress=match.address;
 if(windows.size()!=1 || captures.size()!=1 || !fadeoutsAddress)throw std::runtime_error("Quick Look rendering boundaries unavailable");
 const bool windowOk=install(windowHook,handle,windows[0].address,reinterpret_cast<void*>(&windowDraw));
 const bool fadeoutsOk=install(fadeoutsHook,handle,fadeoutsAddress,reinterpret_cast<void*>(&fadeoutsDraw));
 const bool snapshotOk=install(snapshotHook,handle,captures[0].address,reinterpret_cast<void*>(&snapshot));
 if(!windowOk || !fadeoutsOk || !snapshotOk){
  unhook();
  throw std::runtime_error("Quick Look hooks unavailable: window="+std::to_string(windowOk)+", fadeouts="+std::to_string(fadeoutsOk)+", snapshot="+std::to_string(snapshotOk));
 }
 frameEnd=Event::bus()->m_events.render.stage.listen([](Event::SRenderStageEvent event){if(event.stage==RENDER_POST)pending.reset();});
 command=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:quicklook-order",IPC::Socket1::COMMAND_MATCH_EXACT,[](const IPC::Socket1::SRequest&){return IPC::Socket1::SResponse{"{\"draws\":"+std::to_string(draws)+",\"snapshots\":"+std::to_string(snapshots)+"}"};}});
 return {"quickintosh-quicklook-order","Native Quick Look above Downloads","Quickintosh","1.0.0"};
}
APICALL EXPORT void PLUGIN_EXIT(){
 unhook();
 if(command)HyprlandAPI::unregisterHyprCtlCommand(pluginHandle,command);
 command.reset();
}
