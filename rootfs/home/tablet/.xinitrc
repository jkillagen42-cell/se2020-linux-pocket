#!/bin/sh
# Start X11. The Orchard console has the touchscreen and the framebuffer.
export DISPLAY=:0
exec dbus-run-session -- startxfce4
