#pragma once
#include <cairo/cairo.h>
#include <drm_fourcc.h>
#include <unordered_map>
#include <hyprland/src/render/gl/GLTexture.hpp>

// Shared immutable theme textures: no text rasterization or per-frame PNG decode.
inline std::unordered_map<std::string, SP<Render::ITexture>> qiTrafficTextures;
inline SP<Render::ITexture> qiTrafficTexture(const std::string& kind, const std::string& state, bool dark) {
    const auto name = "titlebutton-" + kind + state + (dark ? "-dark" : "") + "@2.png";
    if (const auto it = qiTrafficTextures.find(name); it != qiTrafficTextures.end()) return it->second;
    auto surface = cairo_image_surface_create_from_png((std::string("@TAHOE_ASSETS@/") + name).c_str());
    if (cairo_surface_status(surface) != CAIRO_STATUS_SUCCESS) { cairo_surface_destroy(surface); return {}; }
    cairo_surface_flush(surface);
    auto texture = makeShared<Render::GL::CGLTexture>(DRM_FORMAT_ARGB8888, cairo_image_surface_get_data(surface),
        cairo_image_surface_get_stride(surface), Vector2D{cairo_image_surface_get_width(surface), cairo_image_surface_get_height(surface)});
    cairo_surface_destroy(surface);
    qiTrafficTextures.emplace(name, texture);
    return texture;
}
