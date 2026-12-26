// SPDX-License-Identifier: GPL-2.0-or-later
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {hitTest, resizedRect} from './geometry.js';
import {SettingsBridge} from './settingsBridge.js';

export default class TrackpadWindowDrag extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._bridge = new SettingsBridge(this._settings);
        this._drag = null;
        this._filter = Clutter.event_add_filter(global.stage,
            event => this._handle(event));
        this._lockSignal = Main.sessionMode.connect('updated', () => {
            if (Main.sessionMode.isLocked)
                this._drag = null;
        });
    }

    disable() {
        if (this._bridge)
            this._bridge.destroy();
        this._bridge = null;
        if (this._filter)
            Clutter.event_remove_filter(this._filter);
        if (this._lockSignal)
            Main.sessionMode.disconnect(this._lockSignal);
        this._filter = 0;
        this._lockSignal = 0;
        this._drag = null;
        this._settings = null;
    }

    _targetAtPointer() {
        const [px, py] = global.get_pointer();
        const actors = global.get_window_actors();
        for (let i = actors.length - 1; i >= 0; i--) {
            const win = actors[i].meta_window;
            if (!win || win.get_window_type() !== Meta.WindowType.NORMAL ||
                win.minimized || !win.showing_on_its_workspace())
                continue;
            const r = win.get_frame_rect();
            if (px < r.x - 6 || px >= r.x + r.width + 6 ||
                py < r.y - 6 || py >= r.y + r.height + 6)
                continue;
            if (win.get_maximized() || win.is_fullscreen())
                return null;
            const hit = hitTest(r, px, py);
            if (!hit || (hit.kind === 'resize' && !win.allows_resize()) ||
                (hit.kind === 'move' && !win.allows_move()))
                return null;
            return {win, hit, rect: {x: r.x, y: r.y, width: r.width, height: r.height}};
        }
        return null;
    }

    _handle(event) {
        if (event.type() !== Clutter.EventType.TOUCHPAD_SWIPE)
            return Clutter.EVENT_PROPAGATE;
        const phase = event.get_gesture_phase();
        if (phase === Clutter.TouchpadGesturePhase.BEGIN) {
            this._drag = null;
            if (Main.sessionMode.isLocked || Main.overview.visible ||
                event.get_touchpad_gesture_finger_count() !== 3)
                return Clutter.EVENT_PROPAGATE;
            const target = this._targetAtPointer();
            if (!target)
                return Clutter.EVENT_PROPAGATE;
            this._drag = {...target, dx: 0, dy: 0};
            return Clutter.EVENT_STOP;
        }
        if (!this._drag)
            return Clutter.EVENT_PROPAGATE;
        if (phase === Clutter.TouchpadGesturePhase.END ||
            phase === Clutter.TouchpadGesturePhase.CANCEL) {
            this._drag = null;
            return Clutter.EVENT_STOP;
        }
        if (phase === Clutter.TouchpadGesturePhase.UPDATE) {
            const [dx, dy] = event.get_gesture_motion_delta_unaccelerated();
            const speed = this._settings.get_double('drag-speed');
            const drag = this._drag;
            drag.dx += dx * speed;
            drag.dy += dy * speed;
            try {
                if (drag.hit.kind === 'resize') {
                    const r = resizedRect(drag.rect, drag.hit.horizontal,
                        drag.hit.vertical, drag.dx, drag.dy);
                    drag.win.move_resize_frame(true, r.x, r.y, r.width, r.height);
                } else {
                    drag.win.move_frame(true, Math.round(drag.rect.x + drag.dx),
                        Math.round(drag.rect.y + drag.dy));
                }
            } catch (_) {
                this._drag = null;
            }
        }
        return Clutter.EVENT_STOP;
    }
}
