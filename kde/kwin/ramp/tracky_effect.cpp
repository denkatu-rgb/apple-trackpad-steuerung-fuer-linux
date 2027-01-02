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
#include "scroll_curve.h"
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
        // Only vertical physical finger-scroll; leave other axes and input alone.
        if (!event || !event->device || !event->device->isTouchpad()
            || event->source != PointerAxisSource::Finger || event->orientation != Qt::Vertical) return false;
        if (event->buttons != Qt::NoButton || event->modifiers != Qt::NoModifier
            || event->deltaV120 != 0 || event->autoscroll || event->delta == 0
            || !std::isfinite(event->delta) || !waylandServer() || waylandServer()->isScreenLocked()) {
            clearCurve(); return false;
        }
        const quint32 vendor = event->device->vendor(), product = event->device->product();
        if (!((vendor == 0x05ac && (product == 0x030e || product == 0x0265))
              || (vendor == 0x004c && product == 0x0265))) {
            clearCurve(); return false;
        }
        const auto *window = input()->pointer()->focus();
        auto *seat = waylandServer()->seat();
        if (!window || !window->inherits("KWin::WaylandWindow") || !window->isNormalWindow() || !window->surface()
            || !seat || seat->focusedPointerSurface() != window->surface()) {
            clearCurve(); return false;
        }
        const QString desktopId = window->desktopFileName();
        const QString appClass = window->resourceClass();
        if (desktopId.isEmpty() || appClass.isEmpty() || desktopId.size() > 200
            || desktopId.contains(QLatin1Char('/')) || desktopId.contains(QLatin1Char('['))
            || desktopId.contains(QLatin1Char(']')) || desktopId.contains(QLatin1Char('\n'))) {
            clearCurve(); return false;
        }
        const KConfigGroup cfg(kwinApp()->config(), QStringLiteral("TrackyScroll"));
        if (!cfg.readEntry("Enabled", false)) { clearCurve(); return false; }
        const KConfigGroup exact = cfg.group(desktopId);
        if (exact.readEntry("ResourceClass", QString()) != appClass) { clearCurve(); return false; }
        const double low = exact.readEntry("VerticalFactor", 1.0);
        if (!std::isfinite(low) || low < 0.25 || low > 4.0) { clearCurve(); return false; }
        double factor=low;
        const double high=exact.readEntry("FastFactor",low);
        const double ramp=exact.readEntry("RampMs",1500.);
        if (exact.readEntry("DynamicEnabled",false) && std::isfinite(high) && high>=low && high<=4.0 && std::isfinite(ramp) && ramp>=0 && ramp<=6000) {
            if (m_device!=event->device || m_window!=window || m_lastLow!=low || m_lastHigh!=high || m_lastRamp!=ramp) {
                clearCurve(); m_device=event->device; m_window=window; m_lastLow=low; m_lastHigh=high; m_lastRamp=ramp;
            }
            factor=m_curve.gain(event->delta,event->timestamp.count(),low,high,ramp/1000.);
        } else clearCurve();
        const qreal adjusted = event->delta * factor;
        if (std::isfinite(adjusted)) event->delta = adjusted;
        // Never consume an event or synthesize another event.
        return false;
    }
private:
    void clearCurve(){ m_curve.reset(); m_device=nullptr; m_window=nullptr; }
    Tracky::ScrollCurve m_curve;
    const InputDevice *m_device=nullptr;
    const Window *m_window=nullptr;
    double m_lastLow=1.,m_lastHigh=1.,m_lastRamp=0.;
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
