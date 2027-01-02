// SPDX-License-Identifier: GPL-2.0-or-later
// Native libinput three-finger drag; no input grabs or synthetic events.
#include "effect/effect.h"
#include "input.h"
#include "device.h"
#include "wayland_server.h"
#include <QPointer>
#include <QDebug>
#include <vector>
#include <algorithm>

namespace KWin {
class TrackyDragEffect final : public Effect {
public:
    TrackyDragEffect() {
        auto *in = input();
        if (!in) return;
        connect(in, &InputRedirection::deviceAdded, this, [this](InputDevice *d){ enable(d); });
        connect(in, &InputRedirection::deviceRemoved, this, [this](InputDevice *d){
            std::erase_if(previous, [d](const Entry &e){return !e.device || e.device.data()==d;});
        });
        for (auto *d : in->devices()) enable(d);
        qInfo() << "Tracky three-finger drag: module loaded, active devices" << previous.size();
    }
    ~TrackyDragEffect() override {
        for (auto &entry : previous) {
            if (!entry.device) continue;
            auto *native = checked(entry.device);
            if (!native || libinput_device_config_3fg_drag_get_enabled(native) != LIBINPUT_CONFIG_3FG_DRAG_ENABLED_3FG)
                continue;
            const auto result = libinput_device_config_3fg_drag_set_enabled(native, entry.prior);
            qInfo() << "Tracky three-finger drag: restored prior mode" << (result==LIBINPUT_CONFIG_STATUS_SUCCESS);
        }
    }
    static bool supported() {return input() && waylandServer();}
    static bool enabledByDefault() {return false;}
    bool isActive() const override {return false;}
    bool blocksDirectScanout() const override {return false;}
private:
    struct Entry {QPointer<LibInput::Device> device; libinput_config_3fg_drag_state prior;};
    std::vector<Entry> previous;
    static libinput_device *checked(InputDevice *d) {
        if (!d || !d->isTouchpad()) return nullptr;
        const auto v=d->vendor(), p=d->product();
        if (!((v==0x05ac && (p==0x030e || p==0x0265)) || (v==0x004c && p==0x0265))) return nullptr;
        auto *ld=qobject_cast<LibInput::Device *>(d);
        if (!ld) return nullptr;
        auto *native=ld->device();
        if (!native || libinput_device_get_user_data(native)!=ld ||
            libinput_device_get_id_vendor(native)!=v || libinput_device_get_id_product(native)!=p ||
            libinput_device_config_3fg_drag_get_finger_count(native)<3) return nullptr;
        return native;
    }
    void enable(InputDevice *d) {
        auto *native=checked(d);
        if (!native) return;
        auto *ld=qobject_cast<LibInput::Device *>(d);
        if (std::any_of(previous.begin(),previous.end(),[ld](const Entry &e){return e.device.data()==ld;})) return;
        const auto prior=libinput_device_config_3fg_drag_get_enabled(native);
        if (prior==LIBINPUT_CONFIG_3FG_DRAG_ENABLED_3FG) return;
        auto result=libinput_device_config_3fg_drag_set_enabled(native, LIBINPUT_CONFIG_3FG_DRAG_ENABLED_3FG);
        if (result==LIBINPUT_CONFIG_STATUS_SUCCESS &&
            libinput_device_config_3fg_drag_get_enabled(native)==LIBINPUT_CONFIG_3FG_DRAG_ENABLED_3FG) {
            previous.push_back({ld,prior});
            qInfo() << "Tracky three-finger drag: enabled on" << ld->sysName();
        } else qWarning() << "Tracky three-finger drag: unsupported or failed on" << ld->sysName();
    }
};
}
KWIN_EFFECT_FACTORY_SUPPORTED_ENABLED(KWin::TrackyDragEffect, "metadata.json",
    return KWin::TrackyDragEffect::supported();, return KWin::TrackyDragEffect::enabledByDefault();)
#include "tracky_drag.moc"
