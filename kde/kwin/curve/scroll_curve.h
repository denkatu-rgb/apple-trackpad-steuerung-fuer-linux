// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace Tracky {
class ScrollCurve {
public:
    void reset() { last_ = 0; velocity_ = 0; sign_ = 0; }
    double velocity() const { return velocity_; }
    double gain(double delta, std::int64_t timestampUs, double low, double high) {
        if (!std::isfinite(delta) || !std::isfinite(low) || !std::isfinite(high)
            || low < .25 || high < low || high > 4 || delta == 0 || timestampUs <= 0) {
            reset(); return std::isfinite(low) && low>=.25 && low<=4 ? low : 1.;
        }
        const int sign = delta < 0 ? -1 : 1;
        if (!last_ || timestampUs <= last_ || timestampUs-last_ > 150000 || sign!=sign_) {
            reset(); last_=timestampUs; sign_=sign; return low;
        }
        const double dt=(timestampUs-last_)*1e-6;
        last_=timestampUs;
        const double instantaneous=std::min(500.,std::abs(delta)/std::max(.001,dt));
        const double alpha=-std::expm1(-dt/.045);
        velocity_ += alpha*(instantaneous-velocity_);
        const double t=std::clamp((velocity_-12.)/(75.-12.),0.,1.);
        const double eased=t*t*(3.-2.*t);
        return low+(high-low)*eased;
    }
private:
    std::int64_t last_=0;
    double velocity_=0;
    int sign_=0;
};
}
