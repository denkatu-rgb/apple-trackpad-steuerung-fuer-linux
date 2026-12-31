/* SPDX-License-Identifier: LGPL-2.0-or-later */
#include <assert.h>
#include <math.h>
#include "../zorin-mutter-coast-packaging/mutter-46.2/src/wayland/meta-trackpad-coast.h"
int main(void) {
  MetaCoastSamples a={0};
  for(int i=1;i<=6;i++) meta_coast_sample(&a,10.0,1000000+10000*i);
  assert(fabs(meta_coast_velocity(&a,1060000)-1000.0)<1e-8);
  assert(meta_coast_velocity(&a,1160000)==0);
  assert(meta_coast_initial(1000,2.4)==2400);
  assert(meta_coast_initial(3000,2.4)==3500);
  assert(meta_coast_initial(4,2.4)==0);
  assert(meta_coast_initial(-100,2.4)==-240);
  double d=meta_coast_distance(1000,224,0,224);
  assert(fabs(d-224*(1-exp(-1)))<1e-8);
  assert(fabs(meta_coast_distance(1000,224,0,112)+meta_coast_distance(1000,224,112,224)-d)<1e-8);
  assert(fabs(meta_coast_distance(-1000,224,0,224)+d)<1e-8);
  assert(meta_coast_distance(1000,0,0,224)==0);
  meta_coast_sample(&a,-10,1070000);assert(meta_coast_velocity(&a,1070000)<0);
  meta_coast_samples_reset(&a); assert(meta_coast_velocity(&a,1060000)==0);
  return 0;
}
