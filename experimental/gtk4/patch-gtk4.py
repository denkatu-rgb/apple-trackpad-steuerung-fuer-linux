#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a private, opt-in GTK4 elastic content experiment, matching Ubuntu 4.14.5."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'gtk/gtkscrolledwindow.c'
s=p.read_text()
original=s
def once(a,b):
    global s
    assert s.count(a)==1, (a[:100],s.count(a))
    s=s.replace(a,b,1)
once('  double                 unclamped_vadj_value;\n', '''  double                 unclamped_vadj_value;
  /* Tracky experimental, per-process, only for smooth scrolls. */
  gboolean               tracky_surface_scroll;
  double                 tracky_offset_x;
  double                 tracky_offset_y;
''')
# Before helper is first needed, private struct + existing prototypes already available.
marker='static void\ngtk_scrolled_window_invalidate_overshoot ('
idx=s.index(marker)
s=s[:idx]+'''/* Tracky: keep logical adjustments bounded; physically translate the child
 * in the existing GTK allocation machinery, including hit-testing.
 * Only enabled in an explicitly launched, isolated test process. */
static gboolean
tracky_enabled (void)
{
  return g_strcmp0 (g_getenv ("TRACKY_GTK_ELASTIC"), "1") == 0;
}

static double
tracky_setting (const char *name, double fallback, double min, double max)
{
  const char *text = g_getenv (name);
  char *end = NULL;
  double v;
  if (!text || !*text)
    return fallback;
  v = g_ascii_strtod (text, &end);
  if (!end || *end != '\\0' || !isfinite (v))
    return fallback;
  return CLAMP (v, min, max);
}

static gboolean
tracky_active (GtkScrolledWindow *sw)
{
  GtkScrolledWindowPrivate *priv = gtk_scrolled_window_get_instance_private (sw);
  return tracky_enabled () && priv->tracky_surface_scroll &&
    (priv->use_indicators || (!priv->hscrollbar_visible && !priv->vscrollbar_visible)) &&
    gtk_settings_get_enable_animations (gtk_widget_get_settings (GTK_WIDGET (sw)));
}

static double
tracky_shift (GtkWidget *bar, double raw)
{
  GtkAdjustment *adj = gtk_scrollbar_get_adjustment (GTK_SCROLLBAR (bar));
  double lower = gtk_adjustment_get_lower (adj);
  double upper = gtk_adjustment_get_upper (adj) - gtk_adjustment_get_page_size (adj);
  double beyond, maximum;
  if (upper <= lower)
    return 0;
  beyond = raw - CLAMP (raw, lower, upper);
  maximum = tracky_setting ("TRACKY_GTK_EDGE_PX", 90.0, 20.0, 160.0);
  /* GTK already limits raw overshoot to 100. Map this range smoothly
   * into the user-tunable visual travel, with increasing resistance. */
  return -copysign (maximum * (1.0 - exp (-fabs (beyond) * 2.0 / maximum)), beyond);
}

static double
tracky_friction (GtkScrolledWindow *sw)
{
  return tracky_active (sw)
    ? 2000.0 / tracky_setting ("TRACKY_GTK_EDGE_MS", 80.0, 40.0, 200.0)
    : OVERSHOOT_FRICTION;
}

'''+s[idx:]
once('''  GtkAllocation child_allocation;
  int overshoot_x, overshoot_y;

  if (!_gtk_scrolled_window_get_overshoot (scrolled_window, &overshoot_x, &overshoot_y))
    return;''','''  GtkAllocation child_allocation;
  int overshoot_x, overshoot_y;
  GtkScrolledWindowPrivate *priv = gtk_scrolled_window_get_instance_private (scrolled_window);
  if (tracky_active (scrolled_window) &&
      (fabs (tracky_shift (priv->hscrollbar, priv->unclamped_hadj_value)) > 0.01 ||
       fabs (tracky_shift (priv->vscrollbar, priv->unclamped_vadj_value)) > 0.01))
    gtk_widget_queue_allocate (GTK_WIDGET (scrolled_window));
  else if (priv->tracky_offset_x != 0 || priv->tracky_offset_y != 0)
    gtk_widget_queue_allocate (GTK_WIDGET (scrolled_window));

  if (!_gtk_scrolled_window_get_overshoot (scrolled_window, &overshoot_x, &overshoot_y))
    return;''')
# only surface-scroll events, clear old raw positions when switching to wheel.
once('''  shifted = (state & GDK_SHIFT_MASK) != 0;

  gtk_scrolled_window_invalidate_overshoot (scrolled_window);''','''  shifted = (state & GDK_SHIFT_MASK) != 0;

  if (tracky_enabled ())
    {
      gboolean surface = gtk_event_controller_scroll_get_unit (scroll) == GDK_SCROLL_UNIT_SURFACE;
      if (priv->tracky_surface_scroll && !surface)
        {
          priv->unclamped_hadj_value = gtk_adjustment_get_value (gtk_scrollbar_get_adjustment (GTK_SCROLLBAR (priv->hscrollbar)));
          priv->unclamped_vadj_value = gtk_adjustment_get_value (gtk_scrollbar_get_adjustment (GTK_SCROLLBAR (priv->vscrollbar)));
        }
      priv->tracky_surface_scroll = surface;
    }
  gtk_scrolled_window_invalidate_overshoot (scrolled_window);''')
# For the experimental branch only, ensure end-of-animation sets an exact bounded value.
once('''  if (retval == G_SOURCE_REMOVE)
    gtk_scrolled_window_cancel_deceleration (scrolled_window);
  else
    gtk_scrolled_window_invalidate_overshoot (scrolled_window);

  return retval;''','''  if (retval == G_SOURCE_REMOVE)
    {
      gtk_scrolled_window_cancel_deceleration (scrolled_window);
      if (tracky_enabled () && priv->tracky_surface_scroll)
        {
          priv->unclamped_hadj_value = gtk_adjustment_get_value (hadjustment);
          priv->unclamped_vadj_value = gtk_adjustment_get_value (vadjustment);
          gtk_widget_queue_allocate (widget);
        }
    }
  else
    gtk_scrolled_window_invalidate_overshoot (scrolled_window);

  return retval;''')
assert s.count('                                       OVERSHOOT_FRICTION,')==2
s=s.replace('                                       OVERSHOOT_FRICTION,','                                       tracky_friction (scrolled_window),')
# old adjustment updates may reset the overshoot; queue final positioning.
once('''    priv->unclamped_vadj_value = gtk_adjustment_get_value (adjustment);
}

static gboolean
gtk_widget_should_animate''','''    priv->unclamped_vadj_value = gtk_adjustment_get_value (adjustment);
  if (priv->tracky_offset_x != 0 || priv->tracky_offset_y != 0)
    gtk_widget_queue_allocate (GTK_WIDGET (scrolled_window));
}

static gboolean
gtk_widget_should_animate''')
# keep parent snapshot & scrollbar ordering unchanged; no duplicate overshoot indicator
once('''  gtk_scrolled_window_snapshot_overshoot (scrolled_window, snapshot);
}''','''  if (!tracky_active (scrolled_window))
    gtk_scrolled_window_snapshot_overshoot (scrolled_window, snapshot);
}''')
once('''  gtk_widget_size_allocate (priv->child, &child_allocation, -1);
}''','''  priv->tracky_offset_x = priv->tracky_offset_y = 0;
  if (tracky_active (swindow))
    {
      priv->tracky_offset_x = tracky_shift (priv->hscrollbar, priv->unclamped_hadj_value);
      priv->tracky_offset_y = tracky_shift (priv->vscrollbar, priv->unclamped_vadj_value);
      if (priv->tracky_offset_x != 0 || priv->tracky_offset_y != 0)
        {
          graphene_point_t point = GRAPHENE_POINT_INIT (child_allocation.x + priv->tracky_offset_x,
                                                        child_allocation.y + priv->tracky_offset_y);
          gtk_widget_allocate (priv->child, child_allocation.width, child_allocation.height, -1,
                               gsk_transform_translate (NULL, &point));
          return;
        }
    }
  gtk_widget_size_allocate (priv->child, &child_allocation, -1);
}''')
# clip shifted child to the scrolled window. Keep this limited to opt-in processes.
once('''  gtk_scrolled_window_set_kinetic_scrolling (scrolled_window, TRUE);

  controller = gtk_event_controller_motion_new ();''','''  gtk_scrolled_window_set_kinetic_scrolling (scrolled_window, TRUE);
  if (tracky_enabled ())
    gtk_widget_set_overflow (widget, GTK_OVERFLOW_HIDDEN);

  controller = gtk_event_controller_motion_new ();''')
# save original exact distro source beside checkout for patch generation.
backup=p.with_suffix('.c.tracky-original')
assert not backup.exists()
backup.write_text(original)
p.write_text(s)
print('Tracky private GTK patch applied')
