// SPDX-License-Identifier: GPL-2.0-or-later
import Gio from 'gi://Gio';

const NAME = 'org.trackpadsteuerung.Settings1';
const PATH = '/org/trackpadsteuerung/Settings1';
const XML = `<node>
  <interface name="org.trackpadsteuerung.Settings1">
    <method name="GetSettings"><arg type="s" direction="out"/></method>
    <method name="SetSettings">
      <arg type="s" direction="in"/>
      <arg type="b" direction="out"/>
    </method>
  </interface>
</node>`;

export class SettingsBridge {
    constructor(dragSettings) {
        this.drag = dragSettings;
        this.pad = new Gio.Settings({schema_id: 'org.gnome.desktop.peripherals.touchpad'});
        this.object = Gio.DBusExportedObject.wrapJSObject(XML, this);
        this.object.export(Gio.DBus.session, PATH);
        this.owner = Gio.bus_own_name_on_connection(Gio.DBus.session, NAME,
            Gio.BusNameOwnerFlags.NONE, null, null);
    }

    GetSettings() {
        return JSON.stringify({
            format: 'trackpad-steuerung', version: 1,
            'drag-speed': this.drag.get_double('drag-speed'),
            'follow-window-pointer': this.drag.get_boolean('follow-window-pointer'),
            'four-finger-enabled': this.drag.get_boolean('four-finger-enabled'),
            'four-finger-threshold': this.drag.get_double('four-finger-threshold'),
            'file-drag-enabled': this.drag.get_boolean('file-drag-enabled'),
            'desktop-drag-enabled': this.drag.get_boolean('desktop-drag-enabled'),
            speed: this.pad.get_double('speed'),
            'natural-scroll': this.pad.get_boolean('natural-scroll'),
            'tap-to-click': this.pad.get_boolean('tap-to-click'),
            'two-finger-scrolling-enabled': this.pad.get_boolean('two-finger-scrolling-enabled'),
        });
    }

    SetSettings(payload) {
        const data = JSON.parse(payload);
        if (!data || typeof data !== 'object' || Array.isArray(data))
            throw new Error('Ungültige Einstellungen');
        const numeric = {'drag-speed': [0.5, 3], speed: [-1, 1], 'four-finger-threshold': [20, 160]};
        const boolean = ['four-finger-enabled', 'follow-window-pointer', 'file-drag-enabled', 'desktop-drag-enabled', 'natural-scroll', 'tap-to-click', 'two-finger-scrolling-enabled'];
        for (const [key, value] of Object.entries(data)) {
            if (key === 'format' && value === 'trackpad-steuerung')
                continue;
            if (key === 'version' && value === 1)
                continue;
            if (Object.hasOwn(numeric, key)) {
                const [min, max] = numeric[key];
                if (typeof value !== 'number' || !Number.isFinite(value) || value < min || value > max)
                    throw new Error('Ungültiger Wert für ' + key);
            } else if (!boolean.includes(key) || typeof value !== 'boolean') {
                throw new Error('Unbekannte oder ungültige Einstellung');
            }
        }
        for (const [key, value] of Object.entries(data)) {
            if (key === 'drag-speed' || key === 'four-finger-threshold')
                this.drag.set_double(key, value);
            else if (key === 'speed')
                this.pad.set_double(key, value);
            else if (['four-finger-enabled', 'follow-window-pointer', 'file-drag-enabled', 'desktop-drag-enabled'].includes(key))
                this.drag.set_boolean(key, value);
            else if (boolean.includes(key))
                this.pad.set_boolean(key, value);
        }
        return true;
    }

    destroy() {
        if (this.owner)
            Gio.bus_unown_name(this.owner);
        if (this.object)
            this.object.unexport();
        this.owner = 0;
        this.object = null;
    }
}
