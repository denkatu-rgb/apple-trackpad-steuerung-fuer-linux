// SPDX-License-Identifier: GPL-2.0-or-later
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import GLib from 'gi://GLib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {hitTest, resizedRect, translatedPointer} from './geometry.js';
import {SettingsBridge} from './settingsBridge.js';
import {FourFingerGestures} from './fourFinger.js';

export default class TrackpadWindowDrag extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._bridge = new SettingsBridge(this._settings);
        this._fourFinger = new FourFingerGestures(this._settings);
        this._drag = null;
        this._pointer = null;
        this._pressed = false;
        this._watchdog = 0;
        this._profilePickTimer = 0;
        this._profileCleanupTimer = 0;
        this._profilePickSignal = this._settings.connect('changed::profile-pick-request',
            () => this._tryProfilePick());
        this._filter = Clutter.event_add_filter(global.stage,
            event => this._handle(event));
        this._lockSignal = Main.sessionMode.connect('updated', () => {
            if (Main.sessionMode.isLocked) {
                this._cancelProfilePick();
                this._drag = null;
                this._releasePointer();
            }
        });
    }

    disable() {
        this._cancelProfilePick();
        if (this._profileCleanupTimer)
            GLib.source_remove(this._profileCleanupTimer);
        this._profileCleanupTimer = 0;
        if (this._profilePickSignal)
            this._settings.disconnect(this._profilePickSignal);
        this._profilePickSignal = 0;
        this._fourFinger?.destroy();
        this._fourFinger = null;
        this._releasePointer();
        this._pointer = null;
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

    _cancelProfilePick() {
        if (this._profilePickTimer) {
            GLib.source_remove(this._profilePickTimer);
            this._profilePickTimer = 0;
        }
    }

    _tryProfilePick() {
        this._cancelProfilePick();
        const request = this._settings.get_string('profile-pick-request');
        if (!/^[0-9a-f]{32}$/.test(request) || Main.sessionMode.isLocked)
            return;
        // Only a deliberate UI request triggers one read. No window names,
        // titles, content, monitoring or network transmission.
        this._profilePickTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 4000, () => {
            this._profilePickTimer = 0;
            if (Main.sessionMode.isLocked ||
                this._settings.get_string('profile-pick-request') !== request)
                return GLib.SOURCE_REMOVE;
            const win = global.display.focus_window;
            let id = '';
            if (win && win.get_client_type() === Meta.WindowClientType.WAYLAND &&
                !this._isDesktop(win)) {
                const candidates = [
                    win.get_gtk_application_id?.(),
                    win.get_sandboxed_app_id?.(),
                    win.get_wm_class?.(),
                ];
                for (const candidate of candidates) {
                    const value = (candidate || '').toLowerCase().replace(/\.desktop$/, '');
                    if (/^[a-z0-9][a-z0-9._-]{0,199}$/.test(value)) {
                        if (value !== 'org.trackpadsteuerung.trackpad.native')
                            id = value;
                        break;
                    }
                }
            }
            const response = request + '|' + id;
            this._settings.set_string('profile-pick-result', response);
            if (this._profileCleanupTimer)
                GLib.source_remove(this._profileCleanupTimer);
            this._profileCleanupTimer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 12, () => {
                this._profileCleanupTimer = 0;
                if (this._settings.get_string('profile-pick-result') === response)
                    this._settings.set_string('profile-pick-result', '');
                if (this._settings.get_string('profile-pick-request') === request)
                    this._settings.set_string('profile-pick-request', '');
                return GLib.SOURCE_REMOVE;
            });
            return GLib.SOURCE_REMOVE;
        });
    }

    _targetAtPointer() {
        const [px, py] = global.get_pointer();
        const actors = global.get_window_actors();
        for (let i = actors.length - 1; i >= 0; i--) {
            const win = actors[i].meta_window;
            if (!win || this._isDesktop(win) || win.get_window_type() !== Meta.WindowType.NORMAL ||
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
            return {win, hit, rect: {x: r.x, y: r.y, width: r.width, height: r.height},
                pointerOffset: {x: px - r.x, y: py - r.y}};
        }
        return null;
    }

    _isDesktop(win) {
        const appId = (win.get_gtk_application_id() || '').toLowerCase();
        const wmClass = (win.get_wm_class() || '').toLowerCase();
        return appId === 'com.rastersoft.ding' || wmClass === 'com.rastersoft.ding' ||
            wmClass === 'ding' || appId === 'zorin-desktop-icons';
    }

    _surfaceAtPointer() {
        const [x, y] = global.get_pointer();
        const contains = win => {
            if (!win || win.minimized || !win.showing_on_its_workspace())
                return false;
            const r = win.get_frame_rect();
            return x >= r.x && y >= r.y && x < r.x + r.width && y < r.y + r.height;
        };
        // Zorin filters desktop windows from get_window_actors(). Check normal
        // windows first so a window covering the desktop always takes priority.
        const actors = global.get_window_actors();
        for (let i = actors.length - 1; i >= 0; i--) {
            const win = actors[i].meta_window;
            if (!contains(win))
                continue;
            if (this._isDesktop(win))
                return 'desktop';
            return (win.get_wm_class() || '').toLowerCase().includes('nautilus')
                ? 'files' : null;
        }
        // The desktop actor can remain in the window group even when the
        // desktop extension omits it from the public window list.
        for (const actor of global.window_group.get_children()) {
            const win = actor.get_meta_window?.() ?? actor.meta_window;
            if (contains(win) && this._isDesktop(win))
                return 'desktop';
        }
        return null;
    }

    _releasePointer() {
        if (this._watchdog) {
            GLib.source_remove(this._watchdog);
            this._watchdog = 0;
        }
        if (this._pressed && this._pointer) {
            this._pressed = false;
            try {
                this._pointer.notify_button(GLib.get_monotonic_time(),
                    Clutter.BUTTON_PRIMARY, Clutter.ButtonState.RELEASED);
            } catch (error) {
                console.error('Trackpad-Steuerung: pointer release', error);
            }
        }
        this._filePosition = null;
    }

    _armWatchdog() {
        if (this._watchdog)
            GLib.source_remove(this._watchdog);
        this._watchdog = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 2500, () => {
            this._watchdog = 0;
            this._releasePointer();
            return GLib.SOURCE_REMOVE;
        });
    }

    _ensurePointer() {
        if (!this._pointer) {
            const seat = Clutter.get_default_backend().get_default_seat();
            this._pointer = seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        }
        return this._pointer;
    }

    _followWindow(drag) {
        if (!this._settings.get_boolean('follow-window-pointer') || drag.pointerFailed)
            return;
        try {
            const pointer = this._ensurePointer();
            if (!pointer)
                throw new Error('Virtual pointer unavailable');
            const point = translatedPointer(drag.rect, drag.pointerOffset, drag.dx, drag.dy);
            pointer.notify_absolute_motion(GLib.get_monotonic_time(), point.x, point.y);
        } catch (error) {
            drag.pointerFailed = true;
            console.error('Trackpad-Steuerung: window pointer', error);
        }
    }

    _startFileDrag() {
        try {
            if (!this._ensurePointer())
                return false;
            const [x, y] = global.get_pointer();
            this._filePosition = {x, y};
            this._pointer.notify_button(GLib.get_monotonic_time(),
                Clutter.BUTTON_PRIMARY, Clutter.ButtonState.PRESSED);
            this._pressed = true;
            this._armWatchdog();
            return true;
        } catch (error) {
            console.error('Trackpad-Steuerung: file drag', error);
            this._releasePointer();
            return false;
        }
    }

    _handle(event) {
        if (event.type() !== Clutter.EventType.TOUCHPAD_SWIPE)
            return Clutter.EVENT_PROPAGATE;
        const fourResult = this._fourFinger.handle(event);
        if (fourResult === Clutter.EVENT_STOP)
            return fourResult;
        const phase = event.get_gesture_phase();
        if (phase === Clutter.TouchpadGesturePhase.BEGIN) {
            this._drag = null;
            this._releasePointer();
            if (Main.sessionMode.isLocked || Main.overview.visible ||
                event.get_touchpad_gesture_finger_count() !== 3)
                return Clutter.EVENT_PROPAGATE;
            const target = this._targetAtPointer();
            if (!target) {
                const surface = this._surfaceAtPointer();
                const enabled = surface === 'files' && this._settings.get_boolean('file-drag-enabled') ||
                    surface === 'desktop' && this._settings.get_boolean('desktop-drag-enabled');
                if (enabled && this._startFileDrag())
                    return Clutter.EVENT_STOP;
                return Clutter.EVENT_PROPAGATE;
            }
            this._drag = {...target, dx: 0, dy: 0};
            return Clutter.EVENT_STOP;
        }
        if (this._pressed) {
            if (phase === Clutter.TouchpadGesturePhase.END ||
                phase === Clutter.TouchpadGesturePhase.CANCEL) {
                this._releasePointer();
                return Clutter.EVENT_STOP;
            }
            if (phase === Clutter.TouchpadGesturePhase.UPDATE) {
                try {
                    const [dx, dy] = event.get_gesture_motion_delta_unaccelerated();
                    const speed = this._settings.get_double('drag-speed');
                    this._filePosition.x += dx * speed;
                    this._filePosition.y += dy * speed;
                    this._pointer.notify_absolute_motion(GLib.get_monotonic_time(),
                        this._filePosition.x, this._filePosition.y);
                    this._armWatchdog();
                } catch (error) {
                    console.error('Trackpad-Steuerung: file movement', error);
                    this._releasePointer();
                }
            }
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
                    this._followWindow(drag);
                }
            } catch (_) {
                this._drag = null;
            }
        }
        return Clutter.EVENT_STOP;
    }
}
