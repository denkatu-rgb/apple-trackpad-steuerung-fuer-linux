# SPDX-License-Identifier: GPL-2.0-or-later
"""User-selected relative slider display; underlying GNOME settings unchanged."""
import math
from gi.repository import GLib
MODE="pointer-center-enabled"
SPEED="pointer-center-speed"
STRENGTH="pointer-center-strength"
KEYS=(MODE,SPEED,STRENGTH)

def clamp(value,lower,upper):
    return min(upper,max(lower,value))

def anchors(lower,upper,reference,enabled=True):
    if not all(math.isfinite(x) for x in (lower,upper,reference)) or upper<=lower:
        raise ValueError("Ungültiger Reglerbereich.")
    ref=clamp(reference,lower,upper)
    if not enabled:
        return ((0.,lower),(100.,upper))
    left=min(.1,(ref-lower)/2.)
    right=min(.1,(upper-ref)/2.)
    return ((0.,lower),(25.,ref-left),(50.,ref),(75.,ref+right),(100.,upper))

def to_value(position,lower,upper,reference,enabled=True):
    if not math.isfinite(position):
        raise ValueError("Ungültige Reglerposition.")
    position=clamp(position,0.,100.)
    points=anchors(lower,upper,reference,enabled)
    for (p0,v0),(p1,v1) in zip(points,points[1:]):
        if position==p0:
            return v0
        if position==p1:
            return v1
        if position<p1:
            return clamp(v0+(v1-v0)*((position-p0)/(p1-p0)),lower,upper)
    return upper

def to_position(value,lower,upper,reference,enabled=True):
    if not math.isfinite(value):
        raise ValueError("Ungültiger Istwert.")
    value=clamp(value,lower,upper)
    ref=clamp(reference,lower,upper)
    # At an extreme the unavailable half of the relative scale is flat.
    # An equal actual value is always displayed at the personal centre.
    if enabled and abs(value-ref)<1e-10:
        return 50.
    points=anchors(lower,upper,reference,enabled)
    for (p0,v0),(p1,v1) in zip(points,points[1:]):
        if value<=v1 and v1>v0:
            return clamp(p0+(p1-p0)*((value-v0)/(v1-v0)),0.,100.)
    return 100.

def capture_reference(local,pad,scroll,history):
    """Only save explicit personal display references; do not write pad/scroll."""
    wanted={SPEED:GLib.Variant("d",pad.get_double("speed")),MODE:GLib.Variant("b",True)}
    if scroll is not None:
        wanted[STRENGTH]=GLib.Variant("d",scroll.get_double("mac-pointer-strength"))
    if any(not local.is_writable(key) for key in wanted):
        return False
    old=[(local,key,history._read(local,key)) for key in wanted]
    try:
        for key,value in wanted.items():
            if local.get_value(key)!=value and not local.set_value(key,value):
                raise ValueError("Persönliche Mitte nicht speicherbar.")
    except (ValueError,TypeError):
        # Only the local reference keys may have changed.
        for settings,key,previous in old:
            if previous[1] is None:settings.reset(key)
            else:settings.set_value(key,previous[1])
        return False
    history.record(old,"Persönliche Mitte")
    return True
