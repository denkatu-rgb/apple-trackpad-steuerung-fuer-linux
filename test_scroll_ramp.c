/* SPDX-License-Identifier: LGPL-2.0-or-later */
#include <assert.h>
#include <math.h>
#include "../zorin-mutter-next/src/backends/native/meta-trackpad-scroll-factor.h"
int main(void)
{
  MetaTrackpadRamp x = {0}, y = {0};
  assert(meta_trackpad_ramp(&x, 10, 1000000, false, 0) == 10);
  meta_trackpad_ramp(&x, 0, 1001000, true, 0);
  assert(fabs(meta_trackpad_ramp(&x, 10, 1100000, false, 100)-3.5)<1e-8);
  assert(fabs(meta_trackpad_ramp(&x, 10, 1150000, false, 100)-6.75)<1e-8);
  assert(meta_trackpad_ramp(&x, 10, 1200000, false, 100)==10);
  assert(fabs(meta_trackpad_ramp(&y, 10, 1200000, false, 100)-3.5)<1e-8);
  assert(fabs(meta_trackpad_ramp(&x, -10, 1210000, false, 100)+3.5)<1e-8);
  assert(meta_trackpad_ramp(&x, 0, 1220000, true, 100)==0);
  assert(!x.active);
  assert(fabs(meta_trackpad_ramp(&x, 10, 1230000, false, 100)-3.5)<1e-8);
  assert(fabs(meta_trackpad_ramp(&x, 10, 1500000, false, 100)-3.5)<1e-8);
  assert(meta_trackpad_scroll_scale(4,250)==1);
  return 0;
}
