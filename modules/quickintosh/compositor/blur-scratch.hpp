#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
// Render targets for the first half of each blur pass, one per sample size in use.
// Surfaces blur one after another, so one target is enough to be correct, but two surfaces of
// different sizes then resize it for each other on every frame: a new GPU allocation per blur.
// Holds no more than the surfaces that are blurring: a target nobody used for a while is freed.
template<class Framebuffer, class Format, std::size_t Slots = 8, std::uint64_t Idle = 240>
class CBlurScratch {
  public:
    // The caller allocates the returned target when its size or format differs.
    Framebuffer& pick(int width, int height, Format format) {
        ++m_uses;
        SSlot* chosen = nullptr;
        for (auto& slot : m_slots) {
            if (slot.framebuffer && slot.width == width && slot.height == height && slot.format == format)
                chosen = &slot;
            else if (slot.framebuffer && m_uses - slot.lastUse > Idle)
                slot = {};
        }
        if (!chosen) {
            chosen = &m_slots.front();
            for (auto& slot : m_slots) {
                if (slot.lastUse < chosen->lastUse)
                    chosen = &slot;
            }
        }
        chosen->width   = width;
        chosen->height  = height;
        chosen->format  = format;
        chosen->lastUse = m_uses;
        return chosen->framebuffer;
    }

  private:
    struct SSlot {
        Framebuffer   framebuffer{};
        int           width   = 0;
        int           height  = 0;
        Format        format  = {};
        std::uint64_t lastUse = 0;
    };
    std::array<SSlot, Slots> m_slots{};
    std::uint64_t            m_uses = 0;
};
