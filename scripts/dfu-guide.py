#!/usr/bin/env python3
"""Graphical, non-destructive DFU guide for the iPhone SE 2020 on Wimblton.

Serves a local page with a karaoke-style button guide, a large countdown,
spoken instructions, beeps, a button diagram and live USB detection.
It never restores, updates or erases the phone.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

IOS_PID, REC_PID, DFU_PID = "12a8", "1281", "1227"

# Correct DFU timings. The 5 s and 10 s values are Apple's direct no-Home-button
# sequence. The recovery values are Orchard's recovery-to-DFU sequence.
PREP_S = 10.0
PRESS_VOLUMES_S = 4.0
HOLD_POWER_MAX_S = 10.0
HOLD_BOTH_IOS_S = 5.0
KEEP_VOL_IOS_S = 10.0
HOLD_BOTH_REC_S = 4.0
KEEP_VOL_REC_S = 12.0

PATHS = {
    "ios": [
        {
            "id": "press_volumes",
            "action": "Press Volume Up once, then press Volume Down once.",
            "speech": "Press Volume Up, then press Volume Down.",
            "seconds": PRESS_VOLUMES_S,
            "mode": "timer",
        },
        {
            "id": "hold_power",
            "action": "Press and hold Side until the screen goes black.",
            "speech": "Press and hold Side until the screen goes black. Keep holding.",
            "seconds": HOLD_POWER_MAX_S,
            "mode": "usb",
        },
        {
            "id": "hold_both_ios",
            "action": "Keep holding Side. Also press and hold Volume Down.",
            "speech": "Keep holding Side. Also press and hold Volume Down.",
            "seconds": HOLD_BOTH_IOS_S,
            "mode": "timer",
        },
        {
            "id": "keep_volume_down",
            "action": "Release Side. Keep holding Volume Down until DFU is detected.",
            "speech": "Release Side. Keep holding Volume Down.",
            "seconds": KEEP_VOL_IOS_S,
            "mode": "timer",
        },
    ],
    "recovery": [
        {
            "id": "hold_both_rec",
            "action": "Press and hold Side and Volume Down together.",
            "speech": "Press and hold Side and Volume Down together.",
            "seconds": HOLD_BOTH_REC_S,
            "mode": "timer",
        },
        {
            "id": "keep_volume_down",
            "action": "Release Side. Keep holding Volume Down until DFU is detected.",
            "speech": "Release Side. Keep holding Volume Down.",
            "seconds": KEEP_VOL_REC_S,
            "mode": "timer",
        },
    ],
}

MODE_LABEL = {
    "none": "USB: no Apple device",
    "normal": "USB: iPhone in iOS mode (05ac:12a8)",
    "recovery": "USB: iPhone in Recovery Mode (05ac:1281)",
    "dfu": "USB: iPhone in DFU mode (05ac:1227)",
}

def usb_mode() -> str:
    for vpath in glob.glob("/sys/bus/usb/devices/*/idVendor"):
        try:
            with open(vpath, encoding="utf-8") as handle:
                if handle.read().strip() != "05ac":
                    continue
            with open(os.path.join(os.path.dirname(vpath), "idProduct"), encoding="utf-8") as handle:
                product = handle.read().strip()
        except OSError:
            continue
        if product == IOS_PID:
            return "normal"
        if product == REC_PID:
            return "recovery"
        if product == DFU_PID:
            return "dfu"
        return "apple:" + product
    return "none"


def usb_serial() -> str:
    try:
        out = subprocess.run(
            ["lsusb", "-v", "-d", "05ac:1227"],
            capture_output=True, text=True, timeout=5,
        ).stdout
    except Exception:
        return ""
    for line in out.splitlines():
        if "iSerial" in line:
            parts = line.split()
            if parts:
                return parts[-1]
    return ""


class Guide:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.mode = usb_mode()
        self.path: str | None = None
        self.phase = "waiting"
        self.phase_start = time.monotonic()
        self.phase_end: float | None = None
        self.total = 0.0
        self.count_mode = "none"
        self.event_mode = self.mode
        self.serial = ""
        self.seq = 0
        self._sync_ready_state()
        threading.Thread(target=self._loop, daemon=True).start()

    # ---- state helpers (call with self.lock held) ----
    def _steps(self) -> list[dict]:
        return PATHS[self.path] if self.path else []

    def _display_path(self) -> str | None:
        if self.path:
            return self.path
        if self.mode == "normal":
            return "ios"
        if self.mode == "recovery":
            return "recovery"
        return None

    def _enter(self, phase: str, seconds: float = 0.0, count_mode: str = "none") -> None:
        self.phase = phase
        self.phase_start = time.monotonic()
        self.total = seconds
        self.phase_end = self.phase_start + seconds if seconds > 0 else None
        self.count_mode = count_mode
        self.seq += 1
        if phase == "hold_power":
            self.event_mode = self.mode

    def _sync_ready_state(self) -> None:
        target = {"normal": "ready_ios", "recovery": "ready_recovery", "dfu": "success"}.get(self.mode, "waiting")
        if self.phase != target:
            self.phase = target
            self.phase_start = time.monotonic()
            self.phase_end = None
            self.total = 0.0
            self.count_mode = "none"
            self.seq += 1
        if self.phase == "success" and not self.serial:
            self.serial = usb_serial()

    def _step_by_id(self, step_id: str) -> dict | None:
        for step in self._steps():
            if step["id"] == step_id:
                return step
        return None

    def _next_step(self) -> dict | None:
        steps = self._steps()
        if self.phase == "prep":
            return steps[0] if steps else None
        for index, step in enumerate(steps):
            if step["id"] == self.phase:
                return steps[index + 1] if index + 1 < len(steps) else None
        return None

    def _loop(self) -> None:
        while True:
            mode = usb_mode()
            with self.lock:
                self.mode = mode
                now = time.monotonic()
                if self.phase != "success" and mode == "dfu":
                    self._enter("success")
                    self.serial = usb_serial()
                elif self.phase in ("waiting", "ready_ios", "ready_recovery"):
                    self._sync_ready_state()
                elif self.phase == "prep":
                    if self.phase_end and now >= self.phase_end:
                        nxt = self._next_step()
                        if nxt:
                            self._enter(nxt["id"], nxt["seconds"], nxt["mode"])
                elif self.phase in ("hold_power", "press_volumes", "hold_both_ios", "keep_volume_down", "hold_both_rec"):
                    step = self._step_by_id(self.phase)
                    if not step:
                        continue
                    advance = False
                    if self.phase == "hold_power":
                        # Live USB detection: the phone restarts when the screen
                        # goes black, so advance on the USB change instead of the
                        # timer. The timer is only a 10 s safety fallback.
                        if mode != self.event_mode:
                            advance = True
                        elif self.phase_end and now >= self.phase_end:
                            advance = True
                    elif self.phase_end and now >= self.phase_end:
                        advance = True
                    if advance:
                        nxt = self._next_step()
                        if nxt:
                            self._enter(nxt["id"], nxt["seconds"], nxt["mode"])
                        else:
                            self._enter("failed")
            time.sleep(0.05)

    # ---- client actions ----
    def start(self) -> None:
        with self.lock:
            if self.phase not in ("ready_ios", "ready_recovery"):
                return
            self.path = "ios" if self.phase == "ready_ios" else "recovery"
            self.serial = ""
            self._enter("prep", PREP_S, "timer")

    def retry(self) -> None:
        mode = usb_mode()
        with self.lock:
            self.mode = mode
            self.serial = ""
            if mode == "dfu":
                self._enter("success")
                self.serial = usb_serial()
            elif mode in ("normal", "recovery"):
                self.path = "ios" if mode == "normal" else "recovery"
                self._enter("prep", PREP_S, "timer")
            else:
                self.path = None
                self.phase = "waiting"
                self.phase_start = time.monotonic()
                self.phase_end = None
                self.total = 0.0
                self.count_mode = "none"
                self.seq += 1

    # ---- view model ----
    def _action_text(self) -> tuple[str, str, str]:
        """Return (action, next_action, speech)."""
        phase = self.phase
        if phase == "waiting":
            return ("Connect the iPhone with the USB cable.",
                    "The guide prepares when the phone appears.", "")
        if phase == "ready_ios":
            return ("Ready in iOS mode. Press START when you can hold the phone.",
                    "10-second preparation countdown, then the button steps.", "")
        if phase == "ready_recovery":
            return ("Ready in Recovery Mode. Press START when you can hold the phone.",
                    "10-second preparation countdown, then the button steps.", "")
        if phase == "prep":
            nxt = self._next_step()
            return ("Get ready. Do not press any buttons yet.",
                    nxt["action"] if nxt else "DFU mode detected.",
                    "Get ready. Do not press any buttons yet. Ten seconds.")
        if phase == "success":
            return ("DFU mode detected. Release all buttons now.", "",
                    "DFU mode detected. Release all buttons.")
        if phase == "failed":
            return ("DFU mode not detected. Release all buttons.",
                    "Press RETRY for another try.",
                    "DFU mode not detected. Release all buttons and try again.")
        step = self._step_by_id(phase)
        if step:
            nxt = self._next_step()
            return (step["action"],
                    nxt["action"] if nxt else "DFU mode detected. Stop.",
                    step["speech"])
        return ("", "", "")

    def _buttons(self) -> dict[str, str]:
        idle = {"volup": "idle", "voldown": "idle", "side": "idle"}
        phase = self.phase
        if phase == "press_volumes":
            return {"volup": "press", "voldown": "next", "side": "idle"}
        if phase == "hold_power":
            return {"volup": "idle", "voldown": "idle", "side": "hold"}
        if phase in ("hold_both_ios", "hold_both_rec"):
            return {"volup": "idle", "voldown": "hold", "side": "hold"}
        if phase == "keep_volume_down":
            return {"volup": "idle", "voldown": "hold", "side": "release"}
        return idle

    def _lines(self) -> list[dict[str, str]]:
        path = self._display_path()
        steps = PATHS[path] if path else PATHS["ios"]
        texts = ["Get ready: do not press any buttons"] + [step["action"] for step in steps] + ["DFU mode detected. Stop."]
        current = -1
        nxt = 0
        if self.phase == "prep":
            current, nxt = 0, 1
        elif self.phase in [step["id"] for step in steps]:
            index = [step["id"] for step in steps].index(self.phase)
            current, nxt = index + 1, index + 2
        elif self.phase == "success":
            current, nxt = len(texts) - 1, -1
        elif self.phase == "failed":
            current, nxt = -1, -1
        lines = []
        for index, text in enumerate(texts):
            if index == current:
                state = "current"
            elif index == nxt:
                state = "next"
            elif current >= 0 and index < current:
                state = "done"
            else:
                state = "upcoming"
            lines.append({"text": text, "state": state})
        return lines

    def snapshot(self) -> dict:
        with self.lock:
            now = time.monotonic()
            counted = self.phase == "prep" or self._step_by_id(self.phase) is not None
            remaining = 0.0
            if counted and self.phase_end:
                remaining = max(0.0, self.phase_end - now)
            action, next_action, speech = self._action_text()
            return {
                "phase": self.phase,
                "path": self._display_path(),
                "mode": self.mode,
                "mode_label": MODE_LABEL.get(self.mode, "USB: Apple device (%s)" % self.mode),
                "action": action,
                "next_action": next_action,
                "speech": speech,
                "seq": self.seq,
                "counted": counted,
                "count_mode": self.count_mode if counted else "none",
                "remaining_ms": round(remaining * 1000),
                "total_ms": round(self.total * 1000) if counted else 0,
                "buttons": self._buttons(),
                "lines": self._lines(),
                "can_start": self.phase in ("ready_ios", "ready_recovery"),
                "can_retry": self.phase == "failed",
                "serial": self.serial,
            }


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>iPhone DFU Guide - Wimblton</title>
<style>
 :root { color-scheme: dark; --green:#22c55e; --green-bright:#34d399; --yellow:#facc15; --amber:#f59e0b; --red:#ef4444; --ink:#e8eefc; --muted:#8fa1c8; --panel:#101830; --line:#243158; }
 * { box-sizing:border-box; }
 body { margin:0; min-height:100vh; background:#080d1a; color:var(--ink); font-family:system-ui,-apple-system,"Segoe UI",sans-serif; transition:background .25s; }
 main { width:100%; max-width:1240px; margin:0 auto; padding:.9rem 1rem 1.4rem; }
 .topbar { display:flex; justify-content:center; gap:.6rem; flex-wrap:wrap; align-items:center; }
 .badge { display:inline-flex; gap:.5rem; align-items:center; font-size:.95rem; padding:.42rem .85rem; border:1px solid var(--line); border-radius:999px; background:var(--panel); }
 .dot { width:.7rem; height:.7rem; border-radius:50%; background:#64748b; }
 .grid { display:grid; grid-template-columns:minmax(0,1.3fr) minmax(220px,.7fr); gap:1.4rem; align-items:center; margin-top:.5rem; }
 .stage { min-width:0; }
 #action { font-size:clamp(1.7rem,4.4vw,3.5rem); font-weight:850; line-height:1.1; margin:.2rem 0 .3rem; color:var(--green-bright); text-shadow:0 0 28px rgba(52,211,153,.25); min-height:1.2em; }
 #next { font-size:clamp(1.1rem,2.4vw,1.9rem); font-weight:750; line-height:1.25; color:var(--yellow); min-height:1.4em; }
 #next:empty { display:none; }
 .clockrow { display:flex; align-items:center; gap:1rem; justify-content:center; margin-top:.4rem; }
 .clock { font-size:clamp(4.2rem,12vw,9.5rem); font-weight:900; line-height:.95; font-variant-numeric:tabular-nums; letter-spacing:-.03em; min-width:2.8ch; text-align:center; }
 .caption { color:var(--muted); font-size:clamp(.9rem,1.7vw,1.1rem); min-height:1.4em; text-align:center; }
 .bar { height:22px; border-radius:999px; background:#17213d; overflow:hidden; margin:.45rem auto .7rem; max-width:820px; border:1px solid var(--line); }
 .bar > div { height:100%; width:0%; border-radius:999px; background:var(--green); transition:background .2s; }
 .lines { display:flex; flex-direction:column; gap:.4rem; margin:.7rem auto 0; max-width:820px; text-align:left; }
 .line { font-size:1.08rem; padding:.42rem .75rem; border-radius:10px; color:#64748b; border:1px solid transparent; transition:background .15s,color .15s; }
 .line.done { color:#4b5b7a; text-decoration:line-through; }
 .line.current { color:#052e16; background:var(--green-bright); font-weight:850; font-size:1.28rem; box-shadow:0 0 26px rgba(52,211,153,.35); }
 .line.next { color:var(--yellow); background:rgba(250,204,21,.07); border-color:rgba(250,204,21,.4); font-weight:700; }
 .diagram-wrap { display:flex; flex-direction:column; align-items:center; }
 .diagram { width:100%; max-height:66vh; filter:drop-shadow(0 12px 24px rgba(0,0,0,.35)); }
 .btn rect { fill:#475569; transition:fill .15s, filter .15s; }
 .btn .name { fill:#94a3b8; font-size:19px; font-weight:700; }
 .btn .tag { fill:#94a3b8; font-size:16px; font-weight:850; letter-spacing:1.5px; }
 .btn[data-state="hold"] rect, .btn[data-state="press"] rect { fill:var(--green); filter:url(#glow); }
 .btn[data-state="hold"] .name, .btn[data-state="press"] .name, .btn[data-state="hold"] .tag, .btn[data-state="press"] .tag { fill:var(--green-bright); }
 .btn[data-state="release"] rect { fill:var(--yellow); filter:url(#glow); }
 .btn[data-state="release"] .name, .btn[data-state="release"] .tag { fill:var(--yellow); }
 .btn[data-state="next"] rect { fill:rgba(250,204,21,.65); }
 .btn[data-state="next"] .name, .btn[data-state="next"] .tag { fill:var(--yellow); }
 .btn[data-state="hold"] rect, .btn[data-state="press"] rect, .btn[data-state="release"] rect { animation:pulse 1s ease-in-out infinite; }
 @keyframes pulse { 50% { opacity:.72; } }
 .body { fill:#1a2444; stroke:#3b4c7a; stroke-width:3; }
 .screen { fill:#0b1226; stroke:#2a3963; stroke-width:2; }
 .scr-title { fill:#9fb2dd; font-size:21px; font-weight:800; }
 .scr-sub { fill:#64748b; font-size:14px; }
 .scr-state { fill:#e2e8f0; font-size:16px; font-weight:700; }
 .controls { display:flex; justify-content:center; gap:.8rem; margin-top:1rem; flex-wrap:wrap; }
 button.ui { font-size:1.35rem; padding:.85rem 2rem; border-radius:14px; border:0; cursor:pointer; font-weight:900; letter-spacing:.02em; display:none; }
 #start { background:var(--green-bright); color:#04230f; font-size:1.7rem; padding:1rem 2.8rem; box-shadow:0 0 30px rgba(52,211,153,.3); }
 #retry { background:var(--yellow); color:#241a00; }
 body[data-phase="ready_ios"] #start, body[data-phase="ready_recovery"] #start { display:inline-block; }
 body[data-phase="failed"] #retry { display:inline-block; }
 .foot { margin-top:.9rem; text-align:center; color:var(--muted); font-size:.95rem; line-height:1.45; }
 .serial { text-align:center; color:var(--muted); font-size:.95rem; word-break:break-all; margin-top:.3rem; }
 body[data-phase="press_volumes"] { background:#0a1733; }
 body[data-phase="hold_power"], body[data-phase="hold_both_ios"], body[data-phase="hold_both_rec"], body[data-phase="prep"] { background:#241402; }
 body[data-phase="hold_power"] .bar > div, body[data-phase="hold_both_ios"] .bar > div, body[data-phase="hold_both_rec"] .bar > div, body[data-phase="prep"] .bar > div { background:var(--amber); }
 body[data-phase="keep_volume_down"] { background:#260c0c; }
 body[data-phase="keep_volume_down"] .bar > div { background:var(--red); }
 body[data-phase="success"] { background:#03210f; }
 body[data-phase="success"] .bar > div { background:var(--green-bright); }
 body[data-phase="success"] #action { color:var(--green-bright); }
 body[data-phase="success"] .screen { fill:#052e16; stroke:#22c55e; }
 body[data-phase="failed"] { background:#240b14; }
 body[data-phase="failed"] #action { color:#fb7185; text-shadow:none; }
 body[data-phase="ready_ios"], body[data-phase="ready_recovery"], body[data-phase="waiting"] { background:#080d1a; }
 .clock.small { font-size:clamp(2.2rem,6vw,4rem); }
 @media (max-width:900px) {
   .grid { grid-template-columns:1fr; }
   .diagram-wrap { order:-1; }
   .diagram { max-height:38vh; }
 }
 @media (max-width:560px) {
   main { padding:2.1rem .7rem 1.2rem; }
   .topbar { gap:.35rem; }
   .badge { font-size:.8rem; padding:.3rem .6rem; }
   .diagram { max-height:24vh; }
   #action { font-size:1.5rem; }
   #next { font-size:1.02rem; }
   .clock { font-size:3.6rem; min-width:0; }
   .line { font-size:.95rem; padding:.35rem .6rem; }
   .line.current { font-size:1.08rem; }
   .bar { height:16px; }
   .foot { font-size:.82rem; }
 }
</style>
</head>
<body data-phase="waiting">
<main>
  <div class="topbar">
    <div class="badge"><span class="dot" id="dot"></span><span id="usb">Checking USB...</span></div>
    <div class="badge" id="sound-badge">Sound starts with START</div>
  </div>
  <div class="grid">
    <section class="stage">
      <div id="action">Connect the iPhone with the USB cable.</div>
      <div id="next"></div>
      <div class="clockrow"><div class="clock" id="clock">...</div></div>
      <div class="caption" id="caption"></div>
      <div class="bar"><div id="fill"></div></div>
      <div class="lines" id="lines"></div>
      <div class="controls">
        <button id="start" class="ui" type="button">START</button>
        <button id="retry" class="ui" type="button">RETRY</button>
      </div>
    </section>
    <section class="diagram-wrap">
      <svg class="diagram" viewBox="0 0 480 540" role="img" aria-label="iPhone SE 2020 buttons: Volume Up and Volume Down on the left, Side on the right">
        <defs>
          <filter id="glow" x="-80%" y="-80%" width="260%" height="260%">
            <feGaussianBlur stdDeviation="6" result="b"/>
            <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>
        <rect class="body" x="170" y="20" width="140" height="500" rx="30"/>
        <rect class="screen" x="180" y="30" width="120" height="480" rx="22"/>
        <text class="scr-title" x="240" y="238" text-anchor="middle">iPhone SE</text>
        <text class="scr-sub" x="240" y="262" text-anchor="middle">2020</text>
        <text class="scr-state" id="scr-state" x="240" y="304" text-anchor="middle">iOS</text>
        <g id="btn-volup" class="btn" data-state="idle">
          <rect x="148" y="118" width="22" height="64" rx="6"/>
          <text class="name" x="136" y="144" text-anchor="end">Volume Up</text>
          <text class="tag" id="tag-volup" x="136" y="168" text-anchor="end"></text>
        </g>
        <g id="btn-voldown" class="btn" data-state="idle">
          <rect x="148" y="198" width="22" height="64" rx="6"/>
          <text class="name" x="136" y="224" text-anchor="end">Volume Down</text>
          <text class="tag" id="tag-voldown" x="136" y="248" text-anchor="end"></text>
        </g>
        <g id="btn-side" class="btn" data-state="idle">
          <rect x="310" y="148" width="22" height="100" rx="6"/>
          <text class="name" x="324" y="190" text-anchor="start">Side</text>
          <text class="name" x="324" y="212" text-anchor="start" style="font-size:14px;font-weight:600">(Power)</text>
          <text class="tag" id="tag-side" x="324" y="236" text-anchor="start"></text>
        </g>
      </svg>
    </section>
  </div>
  <div class="foot">The guide checks USB in real time. The screen-black step advances when USB changes, not on a fixed timer.<br>No restore, update, or erase is performed.</div>
  <div class="serial" id="serial"></div>
</main>
<script>
const $ = (id) => document.getElementById(id);
const TAGS = { hold: 'HOLD', press: 'PRESS', release: 'RELEASE', next: 'NEXT', idle: '' };
const SCREEN_TEXT = {
  waiting: 'iOS', ready_ios: 'iOS', ready_recovery: 'Recovery',
  prep: 'iOS', press_volumes: 'iOS', hold_power: 'Screen black',
  hold_both_ios: 'Hold...', hold_both_rec: 'Hold...',
  keep_volume_down: 'Hold...', success: 'DFU mode', failed: 'iOS'
};
let state = null;
let remaining = 0, total = 0, syncAt = 0;
let lastSeq = null;
let lastBeepSec = null;
let audioReady = false;
let audioCtx = null;

function enableAudio() {
  try {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume();
  } catch (e) {}
  try {
    if ('speechSynthesis' in window) {
      const warm = new SpeechSynthesisUtterance(' ');
      warm.volume = 0;
      window.speechSynthesis.speak(warm);
    }
  } catch (e) {}
  audioReady = true;
  $('sound-badge').textContent = 'Sound on';
}
function beep(freq, dur, when, vol) {
  if (!audioReady || !audioCtx) return;
  const t = audioCtx.currentTime + (when || 0);
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();
  osc.type = 'sine';
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.exponentialRampToValueAtTime(vol || 0.16, t + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  osc.connect(gain); gain.connect(audioCtx.destination);
  osc.start(t); osc.stop(t + dur + 0.03);
}
function speak(text) {
  if (!audioReady || !text || !('speechSynthesis' in window)) return;
  try {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 1.0; u.pitch = 1.0; u.volume = 1.0;
    window.speechSynthesis.speak(u);
  } catch (e) {}
}
function render(s) {
  const previous = state;
  state = s;
  remaining = s.remaining_ms;
  total = s.total_ms;
  syncAt = performance.now();
  document.body.dataset.phase = s.phase;
  $('usb').textContent = s.mode_label;
  $('action').textContent = s.action;
  $('next').textContent = s.next_action ? ('NEXT: ' + s.next_action) : '';
  $('caption').textContent = s.phase === 'prep' ? 'Preparation countdown' :
    (s.count_mode === 'usb' ? 'Watching USB - advances when the phone restarts' :
     (s.phase === 'success' ? 'Confirmed on USB as 05ac:1227' : ''));
  $('serial').textContent = s.serial ? ('USB serial: ' + s.serial) : '';
  $('clock').classList.toggle('small', !s.counted);
  let dot = '#64748b';
  if (s.mode === 'normal') dot = '#4f8cff';
  if (s.mode === 'recovery') dot = '#f59e0b';
  if (s.mode === 'dfu') dot = '#34d399';
  $('dot').style.background = dot;
  for (const key of ['volup', 'voldown', 'side']) {
    const b = $('btn-' + key);
    const st = s.buttons[key] || 'idle';
    b.dataset.state = st;
    $('tag-' + key).textContent = TAGS[st] || '';
  }
  $('scr-state').textContent = SCREEN_TEXT[s.phase] || 'iOS';
  const lines = $('lines');
  lines.innerHTML = '';
  for (const line of s.lines) {
    const div = document.createElement('div');
    div.className = 'line ' + line.state;
    div.textContent = line.text;
    lines.appendChild(div);
  }
  if (s.seq !== lastSeq) {
    lastSeq = s.seq;
    lastBeepSec = null;
    if (audioReady) {
      if (s.phase === 'success') {
        beep(523, 0.14, 0); beep(659, 0.14, 0.14); beep(784, 0.28, 0.28);
      } else if (s.phase === 'failed') {
        beep(220, 0.2, 0); beep(165, 0.3, 0.2);
      }
      speak(s.speech);
    }
  }
  if (previous && previous.phase !== s.phase && s.counted && audioReady) {
    beep(1040, 0.07, 0, 0.1);
  }
}
function tick() {
  const s = state;
  if (s) {
    if (s.counted && total > 0) {
      const left = Math.max(0, remaining - (performance.now() - syncAt));
      $('clock').textContent = (left / 1000).toFixed(1) + ' s';
      $('fill').style.width = Math.min(100, Math.max(0, (1 - left / total) * 100)) + '%';
      const sec = Math.max(0, Math.ceil(left / 1000));
      if (sec > 0 && sec !== lastBeepSec) {
        lastBeepSec = sec;
        const urgent = sec <= 3;
        beep(urgent ? 1175 : 784, urgent ? 0.12 : 0.07, 0, urgent ? 0.2 : 0.13);
      }
    } else {
      let text = '...';
      if (s.phase === 'success') text = 'OK';
      else if (s.phase === 'failed') text = 'X';
      else if (s.phase === 'ready_ios' || s.phase === 'ready_recovery') text = 'START';
      $('clock').textContent = text;
      $('fill').style.width = s.phase === 'success' ? '100%' : '0%';
    }
  }
  requestAnimationFrame(tick);
}
async function poll() {
  try {
    const r = await fetch('/api/state', {cache: 'no-store'});
    render(await r.json());
  } catch (e) {
    $('usb').textContent = 'Guide server not reachable';
  }
  setTimeout(poll, 100);
}
$('start').addEventListener('click', async () => {
  enableAudio();
  await fetch('/api/start', {method: 'POST'});
});
$('retry').addEventListener('click', async () => {
  enableAudio();
  await fetch('/api/retry', {method: 'POST'});
});
tick();
poll();
</script>
</body>
</html>
"""

GUIDE = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    @staticmethod
    def _guide() -> Guide:
        if GUIDE is None:
            raise RuntimeError("guide is not initialized")
        return GUIDE

    def _send(self, code: int, body: bytes = b"", ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path.startswith("/api/state"):
            self._send(200, json.dumps(self._guide().snapshot()).encode("utf-8"))
        else:
            self._send(404, b'{"error":"not found"}')

    def do_POST(self):
        if self.path.startswith("/api/retry"):
            self._guide().retry()
            self._send(204, b"", "text/plain")
        elif self.path.startswith("/api/start"):
            self._guide().start()
            self._send(204, b"", "text/plain")
        else:
            self._send(404, b'{"error":"not found"}')


class Server(ThreadingHTTPServer):
    allow_reuse_address = True


def bind_server(preferred: int) -> Server:
    last_error = None
    for port in range(preferred, preferred + 30):
        try:
            return Server(("127.0.0.1", port), Handler)
        except OSError as exc:
            last_error = exc
    raise SystemExit(f"Could not bind a local port from {preferred} to {preferred + 29}: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Graphical DFU guide for the iPhone SE 2020 (read-only, never restores or erases).")
    parser.add_argument("--port", type=int, default=int(os.environ.get("SE2020_GUIDE_PORT", "8888")))
    parser.add_argument("--no-open", action="store_true", help="do not open the local browser automatically")
    args = parser.parse_args()

    global GUIDE
    GUIDE = Guide()
    preferred = int(os.environ.get("SE2020_GUIDE_PORT", str(args.port)))
    server = bind_server(preferred)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    print(f"DFU guide: {url}", flush=True)
    print("Open the page in a browser. Press START on the page when you are ready.", flush=True)
    should_open = not args.no_open and os.environ.get("SE2020_GUIDE_OPEN", "1") != "0"
    if should_open and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        try:
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
