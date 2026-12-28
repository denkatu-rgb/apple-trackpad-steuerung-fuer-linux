// SPDX-License-Identifier: GPL-2.0-or-later
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import * as AltTab from 'resource:///org/gnome/shell/ui/altTab.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {swipeDirection} from './geometry.js';

// Use the Shell's window switcher for the current application's windows.
const AppWindowsPopup = GObject.registerClass(
class AppWindowsPopup extends AltTab.WindowSwitcherPopup {
    _getWindowList() {
        const focus = global.display.get_focus_window();
        const app = focus && Shell.WindowTracker.get_default().get_window_app(focus);
        const workspace = global.workspace_manager.get_active_workspace();
        return app ? app.get_windows().filter(w => !w.skip_taskbar &&
            (w.is_on_all_workspaces() || w.get_workspace() === workspace)) : [];
    }

    _initialSelection() {
        this._select(0);
    }

    _resetNoModsTimeout() {
        if (this._noModsTimeoutId)
            GLib.source_remove(this._noModsTimeoutId);
        this._noModsTimeoutId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 5000, () => {
            this._noModsTimeoutId = 0;
            this.fadeAndDestroy();
            return GLib.SOURCE_REMOVE;
        });
    }
});

export class FourFingerGestures {
    constructor(settings) {
        this._settings = settings;
        this._gesture = null;
        this._popup = null;
        this._idle = 0;
    }

    _allowed() {
        return !Main.sessionMode.isLocked &&
            (Main.actionMode === Shell.ActionMode.NORMAL ||
             Main.actionMode === Shell.ActionMode.OVERVIEW);
    }

    handle(event) {
        const phase = event.get_gesture_phase();
        if (phase === Clutter.TouchpadGesturePhase.BEGIN) {
            this._gesture = null;
            if (event.get_touchpad_gesture_finger_count() !== 4 ||
                !this._settings.get_boolean('four-finger-enabled') || !this._allowed())
                return Clutter.EVENT_PROPAGATE;
            this._gesture = {dx: 0, dy: 0};
            return Clutter.EVENT_STOP;
        }
        if (!this._gesture)
            return Clutter.EVENT_PROPAGATE;
        if (phase === Clutter.TouchpadGesturePhase.UPDATE) {
            const [dx, dy] = event.get_gesture_motion_delta_unaccelerated();
            this._gesture.dx += dx;
            this._gesture.dy += dy;
        } else if (phase === Clutter.TouchpadGesturePhase.END ||
                   phase === Clutter.TouchpadGesturePhase.CANCEL) {
            const {dx, dy} = this._gesture;
            this._gesture = null;
            if (phase === Clutter.TouchpadGesturePhase.END) {
                const direction = swipeDirection(dx, dy, this._settings.get_double('four-finger-threshold'));
                if (direction) {
                    if (this._idle)
                        GLib.source_remove(this._idle);
                    this._idle = GLib.idle_add(GLib.PRIORITY_DEFAULT, () => {
                        this._idle = 0;
                        if (this._allowed() && this._settings.get_boolean('four-finger-enabled'))
                            this._perform(direction);
                        return GLib.SOURCE_REMOVE;
                    });
                }
            }
        }
        return Clutter.EVENT_STOP;
    }

    _perform(direction) {
        if (direction === 'up') {
            Main.overview.show();
        } else if (direction === 'down') {
            if (Main.overview.visible) {
                Main.overview.hide();
                return;
            }
            if (this._popup)
                this._popup.destroy();
            const popup = new AppWindowsPopup();
            this._popup = popup;
            popup.connect('destroy', () => {
                if (this._popup === popup)
                    this._popup = null;
            });
            if (!popup.show(false, '', 0))
                popup.destroy();
        } else if (Main.sessionMode.hasWorkspaces) {
            const active = global.workspace_manager.get_active_workspace();
            const motion = direction === 'left' ? Meta.MotionDirection.RIGHT : Meta.MotionDirection.LEFT;
            const next = active.get_neighbor(motion);
            if (next !== active)
                Main.wm.actionMoveWorkspace(next);
        }
    }

    destroy() {
        if (this._idle)
            GLib.source_remove(this._idle);
        this._idle = 0;
        this._gesture = null;
        if (this._popup)
            this._popup.destroy();
        this._popup = null;
    }
}
