#pragma once
#include <hyprland/src/render/Renderer.hpp>
#include <hyprland/src/render/SceneResources.hpp>
#include <hyprland/src/desktop/state/WindowState.hpp>
#include <hyprland/src/desktop/view/window/Window.hpp>
#include <hyprland/src/desktop/rule/windowRule/WindowRuleApplicator.hpp>
#include <unordered_map>
#include <algorithm>
#include <hyprland/src/ipc/s1/S1.hpp>
#include <hyprland/src/render/scene/SceneSelection.hpp>
#include <hyprland/src/render/WindowRenderPresentation.hpp>
#include <hyprland/src/managers/screenshare/ScreenshareManager.hpp>
#include <hyprland/src/output/Monitor.hpp>
#include <hyprland/src/workspace/HLWorkspace.hpp>

namespace StreamScene {
inline uint64_t isolatedCopies=0;
inline HANDLE owner=nullptr;
inline SP<IPC::Socket1::SCommand> diagnostics;
inline CFunctionHook* copyHook = nullptr;
inline CFunctionHook* beginHook = nullptr;
inline thread_local bool preparingCopy = false;
inline thread_local Screenshare::CScreenshareFrame* copiedFrame=nullptr;
inline std::unordered_map<int64_t,SP<Render::CSceneResources>> scenes;
using BeginCopy = bool (*)(Screenshare::CScreenshareFrame*, SP<Render::IFramebuffer>);
using BeginRender = bool (*)(Render::IHyprRenderer*, PHLMONITOR, CRegion&, Render::eRenderMode, SP<IHLBuffer>, SP<Render::IFramebuffer>, bool,
    const Render::SRenderOptions&, std::optional<Monitor::CDamageRing::CTransaction>*);
inline bool copy(Screenshare::CScreenshareFrame* frame, SP<Render::IFramebuffer> buffer) {
    const auto previous=preparingCopy;
    const auto previousFrame=copiedFrame;
    const Render::CScopeGuard restore([previous,previousFrame] { preparingCopy=previous;copiedFrame=previousFrame; });
    preparingCopy=true;copiedFrame=frame;
    return reinterpret_cast<BeginCopy>(copyHook->m_original)(frame,std::move(buffer));
}
inline bool begin(Render::IHyprRenderer* renderer, PHLMONITOR output, CRegion& damage, Render::eRenderMode mode,
    SP<IHLBuffer> buffer, SP<Render::IFramebuffer> framebuffer, bool simple, const Render::SRenderOptions& options,
    std::optional<Monitor::CDamageRing::CTransaction>* transaction) {
    auto selected=options;
    const bool protectedScene=preparingCopy && output && !selected.sceneResources && std::ranges::any_of(Desktop::windowState()->windows(),[&](const auto& window) {
        return window && window->m_ruleApplicator->noScreenShare().valueOrDefault() && renderer->shouldRenderWindow(window,output);
    });
    if(protectedScene) {
        ++isolatedCopies;
        // The filtered scene changes pixels outside the original surface's
        // damage. Export all of it, including SHM readback and client damage.
        if(copiedFrame) {
            const auto size=copiedFrame->bufferSize();
            const_cast<CRegion&>(copiedFrame->damage())=CRegion{0,0,size.x,size.y};
        }
        // Filtered exports must not read or overwrite the monitor's blur cache:
        // that cache contains pixels from windows omitted from this stream.
        if(scenes.size()>16)scenes.clear();
        auto& scene=scenes[output->m_id];
        if(!scene)scene=makeShared<Render::CSceneResources>(renderer->createFB("quickintosh private stream blur"));
        selected.sceneResources=scene;
        damage=CRegion{0,0,output->m_transformedSize.x,output->m_transformedSize.y};
    }
    return reinterpret_cast<BeginRender>(beginHook->m_original)(renderer,output,damage,mode,std::move(buffer),std::move(framebuffer),simple,selected,transaction);
}
inline CFunctionHook* monitorHook = nullptr;
inline CFunctionHook* workspaceHook = nullptr;
inline thread_local bool monitorCapture = false;
using MonitorRender = void (*)(Screenshare::CScreenshareFrame*, Render::CRenderContext&);
using WorkspaceRender = void (*)(Render::IHyprRenderer*, Render::CRenderContext&, PHLWORKSPACE, const Time::steady_tp&, Render::eSceneMode);
inline void monitor(Screenshare::CScreenshareFrame* frame, Render::CRenderContext& ctx) {
    const auto previous = monitorCapture;
    const Render::CScopeGuard restore([previous] { monitorCapture = previous; });
    monitorCapture = true;
    reinterpret_cast<MonitorRender>(monitorHook->m_original)(frame, ctx);
}
struct SceneAccess : Render::IHyprRenderer {
    using Render::IHyprRenderer::renderAllClientsForWorkspace;
};
using MonitorScene = void (Render::IHyprRenderer::*)(Render::CRenderContext&, PHLMONITOR, PHLWORKSPACE,
    const Time::steady_tp&, Render::eSceneMode, const Vector2D&, const float&);
inline void workspace(Render::IHyprRenderer* renderer, Render::CRenderContext& ctx, PHLWORKSPACE ws,
                      const Time::steady_tp& now, Render::eSceneMode mode) {
    // The old protected-monitor path selects WORKSPACE_WITH_SHELL, which drops
    // every other special workspace. Keep native monitor selection and its
    // no_screen_share filter. Genuine workspace captures remain scoped.
    if (monitorCapture && ctx.m_renderingCapture && mode == Render::eSceneMode::WORKSPACE_WITH_SHELL && ws) {
        if (const auto output = ws->m_monitor.lock()) {
            const auto render = static_cast<MonitorScene>(&SceneAccess::renderAllClientsForWorkspace);
            (renderer->*render)(ctx, output, ws, now, Render::eSceneMode::MONITOR, {}, 1.f);
            return;
        }
    }
    reinterpret_cast<WorkspaceRender>(workspaceHook->m_original)(renderer, ctx, ws, now, mode);
}
inline void stop() {
    if(diagnostics)HyprlandAPI::unregisterHyprCtlCommand(owner,diagnostics);
    diagnostics.reset();
    if (beginHook) beginHook->unhook();
    if (copyHook) copyHook->unhook();
    beginHook=copyHook=nullptr;
    scenes.clear();
    if (workspaceHook) workspaceHook->unhook();
    if (monitorHook) monitorHook->unhook();
    workspaceHook = monitorHook = nullptr;
}
inline void start(HANDLE handle) {
    owner=handle;
    void* copyAddress=nullptr;void* beginAddress=nullptr;
    for(const auto& match:HyprlandAPI::findFunctionsByName(handle,"beginCopy"))if(match.demangled.starts_with("Screenshare::CScreenshareFrame::beginCopy(") && !match.demangled.contains("clone"))copyAddress=match.address;
    for(const auto& match:HyprlandAPI::findFunctionsByName(handle,"beginRender"))if(match.demangled.starts_with("Render::IHyprRenderer::beginRender(") && !match.demangled.contains("clone"))beginAddress=match.address;
    void* monitorAddress = nullptr;
    void* workspaceAddress = nullptr;
    for (const auto& match : HyprlandAPI::findFunctionsByName(handle,"renderMonitor"))
        if (match.demangled.starts_with("Screenshare::CScreenshareFrame::renderMonitor(") && !match.demangled.contains("clone")) monitorAddress = match.address;
    for (const auto& match : HyprlandAPI::findFunctionsByName(handle,"renderWorkspace"))
        if (match.demangled.starts_with("Render::IHyprRenderer::renderWorkspace(") && match.demangled.contains("Render::eSceneMode") && !match.demangled.contains("clone")) workspaceAddress = match.address;
    if (!copyAddress || !beginAddress || !monitorAddress || !workspaceAddress) throw std::runtime_error("Quickintosh: monitor capture boundaries unavailable");
    copyHook=HyprlandAPI::createFunctionHook(handle,copyAddress,reinterpret_cast<void*>(&copy));
    beginHook=HyprlandAPI::createFunctionHook(handle,beginAddress,reinterpret_cast<void*>(&begin));
    monitorHook = HyprlandAPI::createFunctionHook(handle,monitorAddress,reinterpret_cast<void*>(&monitor));
    workspaceHook = HyprlandAPI::createFunctionHook(handle,workspaceAddress,reinterpret_cast<void*>(&workspace));
    if (!copyHook || !beginHook || !monitorHook || !workspaceHook || !copyHook->hook() || !beginHook->hook() || !monitorHook->hook() || !workspaceHook->hook()) {
        stop(); throw std::runtime_error("Quickintosh: monitor capture hook failed");
    }
    diagnostics=HyprlandAPI::registerHyprCtlCommand(handle,{"quickintosh:stream",IPC::Socket1::COMMAND_MATCH_EXACT,
        [](const IPC::Socket1::SRequest&) {return IPC::Socket1::SResponse{"{\"isolatedCopies\":"+std::to_string(isolatedCopies)+",\"buffers\":"+std::to_string(scenes.size())+"}"};}});
}
}
