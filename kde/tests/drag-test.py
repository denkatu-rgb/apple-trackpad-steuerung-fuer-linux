#!/usr/bin/env python3
import gi,math,json,time
from pathlib import Path
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk
win=Gtk.Window(title='Tracky – Drei-Finger-Prüffenster');win.set_default_size(580,310);win.set_border_width(18)
box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12);win.add(box)
label=Gtk.Label(label='1. In die Fläche einmal tippen.\n2. In der Fläche mit drei Fingern langsam ziehen.\n3. Dann die Titelleiste mit drei Fingern verschieben.');box.pack_start(label,False,False,0)
area=Gtk.EventBox();area.set_hexpand(True);area.set_vexpand(True)
area.get_style_context().add_class('view');area.add(Gtk.Label(label='TESTFLÄCHE\nMit einem und drei Fingern testen'))
box.pack_start(area,True,True,0)
out=Gtk.Label(label='Klicks: 0   Ziehvorgänge: 0');box.pack_start(out,False,False,0)
state={'press':None,'distance':0.0,'clicks':0,'drags':0}
def press(w,e):
 if e.button==1 and e.type==Gdk.EventType.BUTTON_PRESS:state['press']=(e.x,e.y);state['distance']=0.
 return False
def motion(w,e):
 if state['press'] is not None and e.state&Gdk.ModifierType.BUTTON1_MASK:
  x,y=state['press'];state['distance']=max(state['distance'],math.hypot(e.x-x,e.y-y))
 return False
def release(w,e):
 if e.button==1 and state['press'] is not None:
  kind='drag' if state['distance']>12 else 'click'
  state['drags' if kind=='drag' else 'clicks']+=1
  with (Path(__file__).parent/'gestures.jsonl').open('a') as f:f.write(json.dumps({'type':kind,'distance_px':round(state['distance'],1),'timestamp':time.time()})+'\n')
  state['press']=None;out.set_text(f"Klicks: {state['clicks']}   Ziehvorgänge: {state['drags']}")
 return False
area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
area.connect('button-press-event',press);area.connect('motion-notify-event',motion);area.connect('button-release-event',release)
win.connect('destroy',Gtk.main_quit);win.show_all();Gtk.main()
