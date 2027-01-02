// SPDX-License-Identifier: GPL-2.0-or-later
#include "scroll_curve.h"
#include <cassert>
#include <cmath>
#include <iostream>
using Tracky::ScrollCurve;
double steady(double v,int hz){
 ScrollCurve s; double g=0; const long dt=1000000/hz;
 for(long t=1000000;t<2000000;t+=dt)g=s.gain(v*dt/1e6,t,.31,1.);
 return g;
}
int main(){
 for(int hz:{60,125,240}){
  assert(std::abs(steady(10.8,hz)-.31)<1e-8);
  assert(steady(72.6,hz)>.99);
  assert(steady(35,hz)>.31&&steady(35,hz)<1);
  assert(std::abs(steady(35,hz)-steady(35,125))<.002);
 }
 double last=.31;
 for(int v=5;v<120;++v){ double g=steady(v,125); assert(g>=last-1e-8&&g<=1);last=g; }
 ScrollCurve s;assert(s.gain(1,1000,.31,1)==.31);
 for(long t=9000;t<120000;t+=8000)s.gain(.8,t,.31,1);
 assert(s.gain(-1,121000,.31,1)==.31);
 assert(s.gain(-1,400000,.31,1)==.31);
 assert(s.gain(0,401000,.31,1)==.31);
 assert(s.gain(1,402000,.31,1)==.31);
 assert(s.gain(NAN,403000,.31,1)==.31);
 assert(s.gain(1,404000,.31,1)==.31);
 assert(s.gain(1,403000,.31,1)==.31);
 assert(s.gain(1,405000,0,1)==1);
 assert(s.gain(1,406000,.31,.2)==.31);
 // Time envelope at each event rate: immediate, half-ramp, completed, and reversal.
 for (int hz:{60,125,240}) {
  ScrollCurve r; const long dt=1000000/hz; double g=0.;
  for(long t=1000000;t<=1100000;t+=dt)g=r.gain(100.*dt/1e6,t,.31,1.,1.5);
  assert(g<.34);
  for(long t=1100000+dt;t<=1750000;t+=dt)g=r.gain(100.*dt/1e6,t,.31,1.,1.5);
  assert(g>.58&&g<.67);
  for(long t=1750000+dt;t<=2600000;t+=dt)g=r.gain(100.*dt/1e6,t,.31,1.,1.5);
  assert(g>.99);
  assert(r.gain(-1,2600000+dt,.31,1.,1.5)==.31);
 }
 std::cout<<"1.5 second ramp tested at 60/125/240 Hz.\n";
 std::cout<<"Curve: 60/125/240 Hz, monotonic, bounded, reversal, stop, gap and invalid-data tests passed.\n";
 std::cout<<"slow(10.8)="<<steady(10.8,125)<<" fast(72.6)="<<steady(72.6,125)<<" mid(35)="<<steady(35,125)<<"\n";
}
