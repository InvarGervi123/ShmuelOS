"""Subscribe to desktop events without polling hardware or keeping audio open."""
from collections import deque
from pathlib import Path
import subprocess
import sys
import time

import gi
gi.require_version("GUdev", "1.0")
from gi.repository import Gio, GLib, GUdev

PROPS = "org.freedesktop.DBus.Properties"
NM = "org.freedesktop.NetworkManager"
UP = "org.freedesktop.UPower"
LOGIN = "org.freedesktop.login1"
NOTIFY = "org.freedesktop.Notifications"


class Sounds:
    def __init__(self, settings):
        self.settings = settings
        self.last = {}
        self.pending = deque(maxlen=3)
        self.player = None
        self.starting = True

    def emit(self, event, allow_startup=False):
        enabled, volume = self.settings()
        if not enabled or not volume or (self.starting and not allow_startup):
            return GLib.SOURCE_REMOVE
        group = "notification" if event in ("notification", "warning") else event
        now = time.monotonic()
        if now - self.last.get(group, float("-inf")) < (5 if group == "notification" else 2):
            return GLib.SOURCE_REMOVE
        self.last[group] = now
        if len(self.pending) < self.pending.maxlen:
            self.pending.append(event)
        if self.player is None:
            self.advance()
            GLib.timeout_add(100, self.advance)
        return GLib.SOURCE_REMOVE

    def advance(self):
        if self.player is not None and self.player.poll() is None:
            return GLib.SOURCE_CONTINUE
        self.player = None
        if not self.pending:
            return GLib.SOURCE_REMOVE
        self.player = subprocess.Popen(["shmuelos-sound", "play", self.pending.popleft()])
        return GLib.SOURCE_CONTINUE


def run(runtime, state_dir, settings):
    cues = Sounds(settings)
    system = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    session = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    def proxy(bus, name, path, interface, changed):
        service = Gio.DBusProxy.new_sync(bus, Gio.DBusProxyFlags.DO_NOT_AUTO_START,
                                         None, name, path, interface, None)
        service.connect("g-properties-changed", changed)
        return service

    def transition(classifier, effects):
        previous = None

        def changed(service, *_):
            nonlocal previous
            current = classifier(service)
            if current is None:
                return
            before, previous = previous, current
            if before is not None and current in effects and before != current:
                cues.emit(effects[current])

        return changed

    def property_value(service, key):
        value = service.get_cached_property(key)
        return value.unpack() if value is not None else None

    def connected(service):
        state = property_value(service, "State")
        if state in (50, 60, 70):
            return True
        if state in (10, 20, 30):
            return False
        return None

    def battery(service):
        level = property_value(service, "WarningLevel")
        return None if level is None else min(level, 4)

    network = transition(connected, {True: "network-online", False: "network-offline"})
    ac = transition(lambda p: property_value(p, "OnBattery"),
                    {True: "power-disconnected", False: "power-connected"})
    charge = transition(battery, {3: "battery-low", 4: "battery-critical"})
    for name, path, iface, callback in (
        (NM, "/org/freedesktop/NetworkManager", NM, network),
        (UP, "/org/freedesktop/UPower", UP, ac),
        (UP, "/org/freedesktop/UPower/devices/DisplayDevice", UP + ".Device", charge),
    ):
        service = proxy(system, name, path, iface, callback)
        callback(service)
        # Keep the proxy alive for the lifetime of the main loop.
        if name == NM:
            network_proxy = service
        elif iface == UP:
            power_proxy = service
        else:
            display_proxy = service

    def sleep_event(_conn, _sender, _path, _iface, _name, args):
        if not args.unpack()[0]:
            cues.emit("resume")
            return
        try:
            event, when = (runtime / "shmuelos-power-cue").read_text().split()
            if event == "sleep" and time.monotonic() - float(when) < 10:
                return
        except (OSError, ValueError):
            pass
        cues.emit("sleep")

    def lock_event(_conn, _sender, _path, _iface, _name, args):
        cues.emit("lock" if args.unpack()[0] else "unlock")

    system.signal_subscribe(LOGIN, LOGIN + ".Manager", "PrepareForSleep",
                            "/org/freedesktop/login1", None, Gio.DBusSignalFlags.NONE, sleep_event)
    session.signal_subscribe("org.xfce.ScreenSaver", "org.xfce.ScreenSaver", "ActiveChanged",
                             "/org/xfce/ScreenSaver", None, Gio.DBusSignalFlags.NONE, lock_event)

    def usb(_client, action, device):
        if device.get_devtype() == "usb_device" and device.get_property("DEVPATH") and action in ("add", "remove"):
            cues.emit("usb-added" if action == "add" else "usb-removed")

    devices = GUdev.Client.new(["usb"])
    devices.connect("uevent", usb)

    def notification_filter(_connection, message, incoming):
        if incoming and message.get_interface() == NOTIFY and message.get_member() == "Notify":
            body = message.get_body()
            if body is not None and body.get_type_string() == "(susssasa{sv}i)":
                app, replace, _icon, _summary, _text, _actions, hints, _timeout = body.unpack()
                if app != "ShmuelOS" and not replace and not hints.get("suppress-sound") and not (
                        hints.get("sound-name") or hints.get("sound-file")):
                    GLib.idle_add(cues.emit, "warning" if hints.get("urgency") == 2 else "notification")
        # Monitor messages must never be dispatched as requests from this connection.
        return None if incoming and message.get_interface() == NOTIFY else message

    try:
        monitor = Gio.DBusConnection.new_for_address_sync(
            Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None),
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            None, None)
        monitor.add_filter(notification_filter)
        monitor.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                          "org.freedesktop.DBus.Monitoring", "BecomeMonitor",
                          GLib.Variant("(asu)", (["type='method_call',interface='org.freedesktop.Notifications',member='Notify'"], 0)),
                          None, Gio.DBusCallFlags.NONE, 2000, None)
    except GLib.Error as error:
        print(f"Sound notification monitor unavailable: {error.message}", file=sys.stderr)

    def startup():
        state_dir.mkdir(parents=True, exist_ok=True)
        marker = state_dir / "sound-boot-id"
        boot_id = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii")
        try:
            new_boot = marker.read_text() != boot_id
        except OSError:
            new_boot = True
        if new_boot:
            marker.write_text(boot_id)
            cues.emit("startup", True)
        cues.emit("login", True)
        cues.starting = False
        return GLib.SOURCE_REMOVE

    GLib.timeout_add_seconds(3, startup)
    GLib.MainLoop().run()
