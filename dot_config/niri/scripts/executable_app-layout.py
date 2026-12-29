#!/usr/bin/env python3
"""Remembers the keyboard layout per app: niri itself only does global or per window.
Needs track-layout "global" (the default), or niri's own switches get saved as yours."""
import json
import os
import subprocess
from pathlib import Path

STATE = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "niri-app-layouts.json"

layouts = json.loads(STATE.read_text()) if STATE.exists() else {}  # app id -> layout index
apps = {}  # window id -> app id
app = None  # focused app


def focus(new):
    global app
    if new == app:
        return
    app = new
    if app:
        subprocess.run(["niri", "msg", "action", "switch-layout", str(layouts.get(app, 0))])


stream = subprocess.Popen(["niri", "msg", "-j", "event-stream"], stdout=subprocess.PIPE, text=True)
for line in stream.stdout:
    [(kind, data)] = json.loads(line).items()
    if kind == "WindowsChanged":
        apps = {w["id"]: w["app_id"] for w in data["windows"]}
        focus(next((w["app_id"] for w in data["windows"] if w["is_focused"]), None))
    elif kind == "WindowOpenedOrChanged":
        w = data["window"]
        apps[w["id"]] = w["app_id"]
        if w["is_focused"]:
            focus(w["app_id"])
    elif kind == "WindowClosed":
        apps.pop(data["id"], None)
    elif kind == "WindowFocusChanged":
        focus(apps.get(data["id"]))
    elif kind == "KeyboardLayoutSwitched" and app and layouts.get(app, 0) != data["idx"]:
        layouts[app] = data["idx"]
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(layouts))
