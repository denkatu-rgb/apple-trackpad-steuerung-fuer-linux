#include "meta-tracky-dynamic-scroll.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static void
near (double a, double b)
{
  assert(fabs (a-b) < 1e-7);
}

static double
measure (unsigned int rate_hz, double v, double strength, double legacy_gain)
{
  TrackyScrollState s = {0};
  uint64_t dt = 1000000 / rate_hz;
  double raw = v * dt * 1e-6, dx = 0.0, dy = 0.0;
  for (unsigned int i = 1; i < rate_hz * 2; i++)
    {
      dx = raw * legacy_gain;
      dy = 0.0;
      tracky_scroll_apply (&s, i * dt, raw, 0.0, 0, true, false,
                           strength, &dx, &dy);
      near (dy, 0.0);
    }
  return dx/raw;
}

int main (void)
{
  TrackyScrollState s = {0};
  double dx = 0.125, dy = -0.75;
  tracky_scroll_apply (&s, 100000, 1.0, -6.0, 0, false, false, 1.0, &dx, &dy);
  near (dx, 0.125); near (dy, -0.75);
  tracky_scroll_apply (&s, 108000, 1.0, -6.0, 0, true, true, 1.0, &dx, &dy);
  near (dx, 0.125); near (dy, -0.75);
  tracky_scroll_apply (&s, 116000, 1.0, -6.0, 0, true, false, 0.0, &dx, &dy);
  near (dx, 0.125); near (dy, -0.75);
  tracky_scroll_apply (&s, 124000, NAN, -6.0, 0, true, false, 1.0, &dx, &dy);
  near (dx, 0.125); near (dy, -0.75);
  assert (s.last_us == 0);

  double old = tracky_scroll_mix_for_speed(0);
  for (int v=1; v<5000; v++)
    {
      double mix=tracky_scroll_mix_for_speed(v);
      assert(mix>=old && mix>=0 && mix<=1);
      old=mix;
    }

  const unsigned rates[] = {60,125,240};
  for (unsigned int i=0; i<3; i++)
    {
      near(measure(rates[i], 50,1,0.35), 0.35);
      near(measure(rates[i], 1600,1,0.35), 2.5);
      near(measure(rates[i], 3200,1,0.35), 2.5);
      near(measure(rates[i], 1600,2,0.35), 4.0);
      near(measure(rates[i], 1600,0,0.35), 0.35);
      double moderate=measure(rates[i], 800,1,0.35);
      assert(moderate>0.35 && moderate<2.5);
      printf("%u Hz: slow gain %.2f; medium %.3f; fast %.2f; max strength %.2f\n",
             rates[i],measure(rates[i],50,1,0.35),moderate,
             measure(rates[i],1600,1,0.35),measure(rates[i],1600,2,0.35));
    }

  /* Direction, fractionals, zero and stop integrity. */
  tracky_scroll_reset(&s);
  dx=7;dy=-14;
  tracky_scroll_apply(&s, 100000, 10,-20,0,true,false,1,&dx,&dy);
  assert(dx>7 && dy < -14);
  near(dy,-2*dx);
  dx=0; dy=0;
  tracky_scroll_apply(&s, 108000, 0,0,
      TRACKY_SCROLL_FINISH_X|TRACKY_SCROLL_FINISH_Y,true,false,1,&dx,&dy);
  near(dx,0); near(dy,0); assert(s.last_us==0);
  dx=0;dy=0.35;
  tracky_scroll_apply(&s,116000,0,1,0,true,false,1,&dx,&dy);
  near(dx,0);near(dy,0.35);

  /* Old high velocity must not bleed through a gap, reversal or modifier. */
  dx=10;dy=0;
  tracky_scroll_apply(&s,124000,30,0,0,true,false,1,&dx,&dy);
  dx=-0.35;dy=0;
  tracky_scroll_apply(&s,132000,-1,0,0,true,false,1,&dx,&dy);
  near(dx,-0.35);
  dx=0.35;dy=0;
  tracky_scroll_apply(&s,300000,1,0,0,true,false,1,&dx,&dy);
  near(dx,0.35);
  dx=0;dy=7;
  tracky_scroll_apply(&s,308000,30,20,TRACKY_SCROLL_FINISH_X,true,false,1,&dx,&dy);
  near(dx,0);assert(dy>7);
  dx=5;dy=0;
  tracky_scroll_apply(&s,316000,20,0,0,true,true,1,&dx,&dy);
  near(dx,5);assert(s.last_us==0);
  puts("All dynamic-scroll tests passed.");
  return EXIT_SUCCESS;
}
