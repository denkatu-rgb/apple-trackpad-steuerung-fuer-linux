// SPDX-License-Identifier: GPL-2.0-or-later
// Independent Tracky proof of concept for KWin v6.8.1 only.
// No input injection, device grabs, keyboard capture, or compositor replacement.
#include "effect/effect.h"
#include "input.h"
#include "input_event.h"
#include "core/inputdevice.h"
#include "pointer_input.h"
#include "window.h"
#include "wayland_server.h"
#include "wayland/seat.h"
#include "main.h"
#include <KConfigGroup>
#include <KSharedConfig>
#include <cmath>
#include <memory>

namespace KWin {
class TrackyScrollFilter final : public InputEventFilter
{
public:
    // On v6.8.1 InputMethod's axis handler is the default no-op and this is
    // directly before the Forward filter, after lock/popups/Xwayland/internal.
    TrackyScrollFilter() : InputEventFilter(InputFilterOrder::InputMethod)
    {
        if (input()) {
            input()->installInputEventFilter(this);
        }
    }

    bool pointerAxis(PointerAxisEvent *event) override
    {
        if (!event || !event->device || !event->device->isTouchpad()
            || event->source != PointerAxisSource::Finger || event->orientation != Qt::Vertical
            || event->buttons != Qt::NoButton || event->modifiers != Qt::NoModifier
            || event->deltaV120 != 0 || event->autoscroll || event->delta == 0
            || !std::isfinite(event->delta) || !waylandServer() || waylandServer()->isScreenLocked()) {
            return false;
        }
        const quint32 vendor = event->device->vendor(), product = event->device->product();
        if (!((vendor == 0x05ac && (product == 0x030e || product == 0x0265))
              || (vendor == 0x004c && product == 0x0265))) {
            return false;
        }
        const auto *window = input()->pointer()->focus();
        auto *seat = waylandServer()->seat();
        if (!window || !window->inherits("KWin::WaylandWindow") || !window->isNormalWindow() || !window->surface()
            || !seat || seat->focusedPointerSurface() != window->surface()) {
            return false;
        }
        const QString desktopId = window->desktopFileName();
        const QString appClass = window->resourceClass();
        if (desktopId.isEmpty() || appClass.isEmpty() || desktopId.size() > 200
            || desktopId.contains(QLatin1Char('/')) || desktopId.contains(QLatin1Char('['))
            || desktopId.contains(QLatin1Char(']')) || desktopId.contains(QLatin1Char('\n'))) {
            return false;
        }
        const KConfigGroup cfg(kwinApp()->config(), QStringLiteral("TrackyScroll"));
        if (!cfg.readEntry("Enabled", false)) return false;
        const KConfigGroup exact = cfg.group(desktopId);
        if (exact.readEntry("ResourceClass", QString()) != appClass) return false;
        const double factor = exact.readEntry("VerticalFactor", 1.0);
        if (!std::isfinite(factor) || factor < 0.25 || factor > 4.0) return false;
        const qreal adjusted = event->delta * factor;
        if (std::isfinite(adjusted)) event->delta = adjusted;
        // Never consume an event or synthesize another event.
        return false;
    }
};

class TrackyScrollEffect final : public Effect
{
public:
    TrackyScrollEffect()
    {
        if (input() && waylandServer()) m_filter=std::make_unique<TrackyScrollFilter>();
    }
    static bool supported() { return input() && waylandServer(); }
    static bool enabledByDefault() { return false; }
    bool isActive() const override { return false; }
    bool blocksDirectScanout() const override { return false; }
private:
    // InputEventFilter destructor unregisters itself, including on effect unload.
    std::unique_ptr<TrackyScrollFilter> m_filter;
};
}
KWIN_EFFECT_FACTORY_SUPPORTED_ENABLED(KWin::TrackyScrollEffect, "metadata.json",
    return KWin::TrackyScrollEffect::supported();, return KWin::TrackyScrollEffect::enabledByDefault();)
#include "tracky_effect.moc"
