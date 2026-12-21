#!/usr/bin/env python3
"""Unified graphical panel for the iPhone SE 2020 project.

A local web page served on 127.0.0.1. It shows device state, host
compatibility, DFU assistance, exploit feasibility, both development paths,
backup and recovery, hardware qualification, diagnostic logs and project
status. It is read-only toward the phone: it never sends USB requests, never
loads modules, never resets controllers and never erases, restores or
jailbreaks anything.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import glob
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import capabilities  # noqa: E402
import diag  # noqa: E402
import options  # noqa: E402
import qualify  # noqa: E402
import research  # noqa: E402
from gates import GATES, install_blockers, install_gate_reason, next_gate, status_rows  # noqa: E402
from state import StateError, load  # noqa: E402

STATE_LOCK = threading.Lock()
GUIDE_PROC: subprocess.Popen | None = None
BUILD_RESULT: dict[str, Any] | None = None

GUIDE_PORT = int(os.environ.get("SE2020_GUIDE_PORT", "8888"))
PANEL_PORT = int(os.environ.get("SE2020_PANEL_PORT", "8890"))
PANEL_HOST = os.environ.get("SE2020_PANEL_HOST", "127.0.0.1")


def _logs() -> list[dict[str, Any]]:
    directory = ROOT / "logs"
    items: list[dict[str, Any]] = []
    for pattern in ("diag-*.txt", "qualify-*.txt", "*/host.txt"):
        for path in glob.glob(str(directory / pattern)):
            try:
                stat = os.stat(path)
            except OSError:
                continue
            items.append({
                "name": os.path.relpath(path, ROOT),
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    return sorted(items, key=lambda item: item["modified"], reverse=True)[:20]


def _gates_view() -> dict[str, Any]:
    try:
        gates = load(ROOT)
    except StateError as exc:
        return {"error": str(exc), "rows": [], "blockers": [], "next": None, "summary": ""}
    rows = status_rows(gates)
    nxt = next_gate(gates)
    return {
        "rows": rows,
        "blockers": list(install_blockers(gates)),
        "install_reason": install_gate_reason(gates),
        "next": nxt,
        "next_test": GATES[nxt].phone_test if nxt else "",
        "summary": "No phone gate has passed yet." if all(r["status"] != "pass" for r in rows)
        else "Some phone gates are recorded.",
    }


def build_state() -> dict[str, Any]:
    """Return the cached panel state. Safe to call repeatedly."""
    sysfs = os.environ.get("SE2020_SYSFS", "/sys")
    report = diag.full_report(sysfs)
    snapshot = diag.redact_snapshot(report["snapshot"])
    iphone = snapshot["iphone"]
    cap_groups = capabilities.grouped()
    with STATE_LOCK:
        build = BUILD_RESULT
    return {
        "device": iphone,
        "capabilities": {
            "all": capabilities.CAPABILITIES,
            "groups": cap_groups,
            "verified_count": len(cap_groups["verified"]),
            "total_count": len(capabilities.CAPABILITIES),
        },
        "recovery": qualify.RECOVERY_STEPS,
        "host": {
            "hostname": snapshot["hostname"],
            "kernel": snapshot["kernel"],
            "arch": snapshot["arch"],
            "distro": snapshot["distro"],
            "virtualization": snapshot["virtualization"],
            "usb_sysfs_present": snapshot["usb_sysfs_present"],
            "kernel_headers": snapshot["kernel_headers"],
            "tools": snapshot["tools"],
            "udev_rules": snapshot["udev_rules"],
            "usb_devices": snapshot["usb_devices"],
            "ios_info": snapshot.get("ios_info", {}),
        },
        "controllers": snapshot["controllers"],
        "compatibility": report["compatibility"],
        "research": {
            "date": research.RESEARCH_DATE,
            "path_a": research.PATH_A,
            "path_b": research.PATH_B,
            "pc_only": research.PC_ONLY_FEASIBILITY,
            "backup": research.BACKUP_RECOVERY,
            "options": {
                "ranked": options.rank(),
                "criteria": [list(item) for item in options.CRITERIA],
                "lightweight": options.lightweight_analysis(),
                "recommended": options.recommended(),
            },
        },
        "gates": _gates_view(),
        "logs": _logs(),
        "build": build,
        "module_loaded": build.get("module_loaded") if build else os.path.isdir("/sys/module/se2020_xhci"),
    }


def save_log() -> str:
    sysfs = os.environ.get("SE2020_SYSFS", "/sys")
    report = diag.full_report(sysfs)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    directory = ROOT / "logs"
    directory.mkdir(exist_ok=True)
    path = directory / f"diag-{stamp}.txt"
    text = diag.format_report(report["snapshot"], report["compatibility"], redact=True)
    path.write_text(text + "\n", encoding="utf-8")
    return str(path.relative_to(ROOT))


def run_build_check() -> dict[str, Any]:
    global BUILD_RESULT
    result = diag.build_check(ROOT)
    with STATE_LOCK:
        BUILD_RESULT = result
    return result


def run_qualification_ui() -> dict[str, Any]:
    """One-click read-only qualification. Writes only a local redacted report."""
    result = qualify.run_qualification(ROOT, save=True)
    return {
        "ok": result["ok"],
        "warnings": result["warnings"],
        "path": result["path"],
        "json_path": result["json_path"],
        "self_test": {"passed": result["self_test"]["passed"], "total": result["self_test"]["total"]},
        "payload_test_ok": bool(result["build"].get("payload_test", {}).get("ok")),
        "module_ok": bool(result["build"].get("module", {}).get("ok")),
        "module_loaded": result["build"].get("module_loaded"),
        "blockers": result["gates"].get("blockers", []),
    }


def read_report(name: str) -> tuple[str, str]:
    """Read a redacted diagnostic/qualification report from logs/ only."""
    candidate = (ROOT / name).resolve()
    logs = (ROOT / "logs").resolve()
    if not name.startswith("logs/") or ".." in Path(name).parts or logs not in candidate.parents:
        return "", "report must be under logs/"
    if candidate.suffix != ".txt" or not candidate.name.startswith(("diag-", "qualify-")):
        return "", "only diag-*.txt and qualify-*.txt reports are readable"
    if not candidate.is_file():
        return "", "report not found"
    if candidate.stat().st_size > 512 * 1024:
        return "", "report is too large to display"
    return candidate.read_text(encoding="utf-8", errors="replace"), ""


def start_guide() -> dict[str, Any]:
    """Start the existing graphical DFU guide as a local page. No phone write."""
    global GUIDE_PROC
    url = f"http://127.0.0.1:{GUIDE_PORT}/"
    with STATE_LOCK:
        if GUIDE_PROC is not None and GUIDE_PROC.poll() is None:
            return {"url": url, "started": False}
        script = ROOT / "scripts" / "dfu-guide.py"
        if not script.exists():
            return {"url": "", "started": False, "error": "scripts/dfu-guide.py is missing"}
        env = {**os.environ, "SE2020_GUIDE_PORT": str(GUIDE_PORT), "SE2020_GUIDE_OPEN": "0"}
        GUIDE_PROC = subprocess.Popen(
            [sys.executable, str(script), "--port", str(GUIDE_PORT), "--no-open"],
            cwd=str(ROOT), env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    return {"url": url, "started": True}


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>iPhone SE 2020 — OS Selection Panel</title>
<link rel="icon" href="data:,">
<style>
 :root { color-scheme: dark; --bg:#0b1020; --panel:#121a30; --line:#253252; --ink:#e6edf9; --muted:#93a4c7;
   --green:#34d399; --yellow:#fbbf24; --red:#f87171; --blue:#60a5fa; --violet:#c084fc; }
 * { box-sizing:border-box; }
 body { margin:0; background:var(--bg); color:var(--ink); font-family:system-ui,-apple-system,"Segoe UI",sans-serif; line-height:1.45; }
 header { padding:1rem 1.4rem; border-bottom:1px solid var(--line); display:flex; gap:1rem; flex-wrap:wrap; align-items:center; justify-content:space-between; background:#0e1528; }
 h1 { font-size:1.25rem; margin:0; }
 .sub { color:var(--muted); font-size:.85rem; }
 nav { display:flex; gap:.4rem; flex-wrap:wrap; padding:.7rem 1.4rem; border-bottom:1px solid var(--line); background:#0d1426; position:sticky; top:0; z-index:6; }
 nav button { background:#1a2542; color:var(--ink); border:1px solid var(--line); border-radius:999px; padding:.35rem .8rem; cursor:pointer; font-size:.85rem; }
 nav button.active { background:var(--blue); color:#04122b; border-color:var(--blue); font-weight:700; }
 main { max-width:1180px; margin:0 auto; padding:1rem 1.2rem 3rem; }
 section { margin-top:1.2rem; }
 section.hidden { display:none; }
 h2 { font-size:1.1rem; margin:0 0 .6rem; }
 .card { background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:.9rem 1rem; margin-bottom:.7rem; }
 .row { display:flex; gap:.6rem; flex-wrap:wrap; align-items:center; }
 .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:.7rem; }
 .kv { display:grid; grid-template-columns:170px 1fr; gap:.25rem .7rem; font-size:.92rem; }
 .kv dt { color:var(--muted); }
 .kv dd { margin:0; word-break:break-word; }
 .badge { display:inline-block; padding:.12rem .55rem; border-radius:999px; font-size:.72rem; font-weight:800; letter-spacing:.02em; white-space:nowrap; }
 .b-VERIFIED, .b-HOST-DEV-COMPLETE, .b-pass { background:rgba(52,211,153,.16); color:var(--green); border:1px solid rgba(52,211,153,.4); }
 .b-EXPERIMENTAL, .b-AWAITING-PHYSICAL-TEST, .b-PHONE-TEST-REQUIRED, .b-GATED { background:rgba(251,191,36,.14); color:var(--yellow); border:1px solid rgba(251,191,36,.4); }
 .b-UNAVAILABLE, .b-fail { background:rgba(248,113,113,.14); color:var(--red); border:1px solid rgba(248,113,113,.4); }
 .b-REQUIRES-RP2350-HARDWARE { background:rgba(192,132,252,.14); color:var(--violet); border:1px solid rgba(192,132,252,.4); }
 .b-SUPPORTED-BY-VENDOR { background:rgba(96,165,250,.16); color:var(--blue); border:1px solid rgba(96,165,250,.4); }
 table.rank { width:100%; min-width:900px; border-collapse:collapse; font-size:.85rem; margin-top:.5rem; }
 table.rank th, table.rank td { border-bottom:1px solid var(--line); padding:.4rem .35rem; text-align:left; vertical-align:top; }
 table.rank th { color:var(--muted); font-weight:600; font-size:.75rem; }
 table.rank td.num { text-align:center; font-variant-numeric:tabular-nums; }
 table.rank td:nth-child(2) { min-width:260px; }
 .scroll { overflow-x:auto; }
 .b-missing { background:rgba(147,164,199,.12); color:var(--muted); border:1px solid var(--line); }
 .item { border-top:1px solid var(--line); padding:.55rem 0; }
 .item:first-child { border-top:0; }
 .item .name { font-weight:650; }
 .item .detail { color:var(--muted); font-size:.86rem; margin-top:.15rem; }
 .mode { font-size:1.35rem; font-weight:800; }
 .mode.normal { color:var(--blue); } .mode.recovery { color:var(--yellow); }
 .mode.dfu, .mode.pwned_dfu { color:var(--green); } .mode.none { color:var(--muted); }
 button.act { background:var(--blue); color:#04122b; border:0; border-radius:9px; padding:.5rem .9rem; font-weight:700; cursor:pointer; }
 button.act.alt { background:#1e2a48; color:var(--ink); border:1px solid var(--line); }
 button.act:disabled { opacity:.5; cursor:default; }
 .muted { color:var(--muted); }
 .warn { color:var(--yellow); }
 pre { background:#0a1122; border:1px solid var(--line); border-radius:8px; padding:.7rem; overflow:auto; font-size:.8rem; max-height:340px; white-space:pre-wrap; }
 a { color:var(--blue); }
 code { background:#0a1122; padding:.05rem .3rem; border-radius:5px; font-size:.86em; }
 .live { width:.65rem; height:.65rem; border-radius:50%; display:inline-block; background:#64748b; }
 .split { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:.7rem; }
 .col { border:1px solid var(--line); border-radius:10px; padding:.7rem .8rem; background:#0f172c; }
 .col h3 { font-size:.92rem; margin:.1rem 0 .45rem; }
 .rec { border:1px solid var(--line); border-radius:10px; padding:.7rem .85rem; margin-bottom:.6rem; background:#0f172c; }
 .rec h3 { font-size:.95rem; margin:.1rem 0 .35rem; }
 .rec ol { margin:.2rem 0 .2rem 1.25rem; padding:0; }
 .rec li { margin:.28rem 0; font-size:.88rem; }
 .okline { color:var(--green); } .flagline { color:var(--yellow); }
 pre.report { max-height:420px; }
 footer { text-align:center; color:var(--muted); font-size:.8rem; margin-top:2rem; }
 @media (max-width:640px) { .kv { grid-template-columns:1fr; } nav { padding:.55rem .7rem; } main { padding:.8rem .7rem 2rem; } }
 @media print { body { background:#fff; color:#111; } .card,.col,.rec { background:#fff; border-color:#999; } nav, .live, button { display:none !important; } section.hidden { display:block !important; } a { color:#0645ad; } }
</style>
</head>
<body>
<header>
  <div><h1>iPhone SE 2020 (D79/A13) — OS Selection Panel</h1><div class="sub">Objective: the most reliable, functional OS for this phone · Wimblton host · read-only toward the phone · no exploit is sent from this panel</div></div>
  <div class="row"><span class="live" id="live"></span><span id="mode-badge" class="badge b-missing">checking...</span><span class="sub" id="updated"></span></div>
</header>
<nav id="nav"></nav>
<main>
  <section id="sec-os"><h2>Operating-system options (evidence ranking)</h2><div class="card" id="os"></div></section>
  <section id="sec-caps"><h2>Capability split: physically verified versus experimental</h2><div class="card" id="caps"></div></section>
  <section id="sec-device"><h2>Device information</h2><div class="card" id="device"></div></section>
  <section id="sec-host"><h2>Host compatibility</h2><div class="card" id="host"></div></section>
  <section id="sec-dfu"><h2>DFU assistance</h2><div class="card" id="dfu"></div></section>
  <section id="sec-exploit"><h2>PC-only exploit research and readiness</h2><div class="card" id="exploit"></div></section>
  <section id="sec-linux"><h2>Native Linux development (Path A)</h2><div class="card" id="linux"></div></section>
  <section id="sec-ios"><h2>iOS downgrade and jailbreak research (Path B)</h2><div class="card" id="ios"></div></section>
  <section id="sec-backup"><h2>Backup and recovery</h2><div class="card" id="backup"></div></section>
  <section id="sec-hw"><h2>Hardware qualification</h2><div class="card" id="hw"></div></section>
  <section id="sec-qualify"><h2>One-click qualification and recovery report</h2><div class="card">
    <div class="row"><button class="act" id="btn-qualify">Run one-click qualification (read-only)</button><span class="muted" id="qualify-msg">Diagnostics, simulated-device self-tests, compile check and host doctor. Writes a redacted report under logs/.</span></div>
    <div id="qualify-out"></div>
    <div class="detail" style="margin-top:.6rem">Command line: <code>se2020-linux qualify</code> or <code>bash scripts/qualify-wimbledon.sh</code>. It never loads a module, resets USB or writes to the phone.</div>
  </div></section>
  <section id="sec-logs"><h2>Diagnostic logs</h2><div class="card">
    <div class="row"><button class="act" id="btn-log">Save redacted diagnostic report</button><span class="muted" id="log-msg"></span></div>
    <div class="item" style="margin-top:.6rem"><div class="name">Saved files under logs/</div><div id="logs-list"></div></div>
    <div class="detail" style="margin-top:.5rem">Reports are saved with the phone serial and ECID redacted. Terminal: <code>python3 launcher/diag.py --save-log</code>.</div>
  </div></section>
  <section id="sec-status"><h2>Project status</h2><div class="card" id="status"></div></section>
  <section id="sec-recovery"><h2>Recovery instructions</h2><div class="card" id="recovery"></div></section>
</main>
<footer>Labels: VERIFIED = proven on hardware, HOST DEV COMPLETE = host code only, EXPERIMENTAL = not proven on hardware, AWAITING PHYSICAL TEST = needs the phone, UNAVAILABLE = blocked today, REQUIRES RP2350 HARDWARE = needs extra hardware. No phone data is written by this panel.</footer>
<script>
const SECTIONS = [
  ["os","OS options"],["caps","Capabilities"],["device","Device"],["host","Host"],["dfu","DFU"],["exploit","PC-only exploit"],
  ["linux","Linux path"],["ios","iOS path"],["backup","Backup"],["hw","Hardware"],
  ["qualify","Qualify"],["logs","Logs"],["status","Status"],["recovery","Recovery"]
];
const nav = document.getElementById('nav');
let current = 'all';
function badge(text) {
  const cls = 'b-' + String(text).replace(/\s+/g, '-');
  return `<span class="badge ${cls}">${esc(text)}</span>`;
}
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function items(list) {
  return (list || []).map(it => `<div class="item"><div class="row"><span class="name">${esc(it.name)}</span>${badge(it.status)}</div><div class="detail">${esc(it.detail)}</div></div>`).join('');
}
function sources(list) {
  return '<div class="detail" style="margin-top:.5rem">Sources: ' + list.map(([n,u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(n)}</a>`).join(' · ') + '</div>';
}
function render(s) {
  lastState = s;
  const d = s.device, dv = d.device || {};
  const o = s.research.options, rec = o.recommended;
  const crit = o.criteria;
  document.getElementById('os').innerHTML = `
    <div class="row"><span class="name">Best supported choice today:</span><b>${esc(rec.name)}</b>${badge(rec.status)}<span class="muted">score ${rec.score}/5</span></div>
    <div class="detail" style="margin:.4rem 0">${esc(rec.evidence)}</div>
    <div class="scroll"><table class="rank"><thead><tr><th>#</th><th>Option</th><th>Status</th>${crit.map(c => `<th>${esc(c[1])}</th>`).join('')}<th>Score</th></tr></thead><tbody>
      ${o.ranked.map(r => `<tr><td class="num">${r.rank}</td><td><b>${esc(r.name)}</b><div class="detail">${esc(r.kind)} · needs: ${esc(r.requires)}</div><div class="detail">limits: ${esc(r.limits)}</div></td><td>${badge(r.status)}</td>${crit.map(c => `<td class="num">${r.scores[c[0]] ?? 0}</td>`).join('')}<td class="num"><b>${r.score}</b></td></tr>`).join('')}
    </tbody></table></div>
    <div class="detail" style="margin-top:.4rem">Scores 0–5 are evidence judgements, not hardware results. No alternative OS has a verified physical D79 boot result.</div>
    <div class="item" style="margin-top:.7rem"><div class="name">${esc(o.lightweight.title)}</div><div class="detail">${esc(o.lightweight.conclusion)}</div>${o.lightweight.points.map(p => `<div class="detail">• ${esc(p)}</div>`).join('')}</div>`;
  const modeBadge = document.getElementById('mode-badge');
  modeBadge.className = 'badge ' + ({none:'b-missing',normal:'b-EXPERIMENTAL',recovery:'b-EXPERIMENTAL',dfu:'b-EXPERIMENTAL',pwned_dfu:'b-VERIFIED',other_apple:'b-missing'}[d.mode] || 'b-missing');
  modeBadge.textContent = d.mode === 'none' ? 'no iPhone seen' : d.mode.replace('_', ' ').toUpperCase();
  document.getElementById('live').style.background = d.present ? '#34d399' : '#64748b';
  document.getElementById('updated').textContent = 'updated ' + new Date().toLocaleTimeString();

  document.getElementById('device').innerHTML = d.present ? `
    <div class="mode ${esc(d.mode)}">${esc(d.label)}</div>
    <div class="muted" style="margin:.3rem 0 .7rem">${esc(d.next_step)}</div>
    <dl class="kv">
      <dt>USB ID</dt><dd>${esc(d.usb_id)} ${d.cpid ? '· CPID ' + esc(d.cpid) : ''} ${d.pwnd ? '· PWND:[' + esc(d.pwnd) + ']' : ''}</dd>
      <dt>Product / maker</dt><dd>${esc(dv.product_name || 'unknown')} / ${esc(dv.vendor_name || 'unknown')}</dd>
      <dt>Serial</dt><dd>${esc(dv.serial || '(none)')}</dd>
      <dt>Bus / device / path</dt><dd>${esc(dv.busnum || '?')} / ${esc(dv.devnum || '?')} / ${esc(dv.devpath || '?')}</dd>
      <dt>USB version / speed</dt><dd>${esc(dv.usb_version || '?')} / ${esc(dv.speed_mbps || '?')} Mbps</dd>
      <dt>Controller</dt><dd>${esc(dv.controller || 'unknown')}</dd>
      <dt>iOS firmware</dt><dd>${(s.host.ios_info && s.host.ios_info.available) ? esc(Object.entries(s.host.ios_info.fields).map(([k,v]) => k + '=' + v).join(' · ')) : esc((s.host.ios_info || {}).reason || 'not queried')}</dd>
      <dt>Device node</dt><dd>${esc((dv.device_node||{}).path || 'unknown')} ${(dv.device_node||{}).exists ? ((dv.device_node||{}).readable ? '· readable' : '· not readable') + ' ' + ((dv.device_node||{}).writable ? '· writable' : '· not writable') : '· not present'}</dd>
    </dl>` : `<div class="mode none">${esc(d.label)}</div><div class="muted" style="margin-top:.4rem">${esc(d.next_step)}</div>`;

  const t = s.host.tools, present = Object.keys(t).filter(k => t[k]), missing = Object.keys(t).filter(k => !t[k]);
  document.getElementById('host').innerHTML = `
    <dl class="kv">
      <dt>Host</dt><dd>${esc(s.host.hostname)} · ${esc((s.host.distro||{}).PRETTY_NAME || 'unknown Linux')}</dd>
      <dt>Kernel / arch</dt><dd>${esc(s.host.kernel)} / ${esc(s.host.arch)}</dd>
      <dt>System vendor</dt><dd>${esc(s.host.virtualization || 'unknown')}</dd>
      <dt>USB bus visible</dt><dd>${s.host.usb_sysfs_present ? 'yes' : 'no — no USB bus in this environment'}</dd>
      <dt>Kernel headers</dt><dd>${s.host.kernel_headers ? 'present' : 'missing'}</dd>
      <dt>udev rules</dt><dd>${esc((s.host.udev_rules||[]).join(', ') || 'none found')}</dd>
      <dt>Tools present</dt><dd>${esc(present.join(', ') || 'none')}</dd>
      <dt>Tools missing</dt><dd class="warn">${esc(missing.join(', ') || 'none')}</dd>
    </dl>
    <div class="detail" style="margin-top:.6rem">Other USB devices: ${esc((s.host.usb_devices||[]).filter(x => x.vendor !== '05ac').map(x => x.usb_id + ' ' + (x.product_name||'')).join('; ') || 'none visible')}</div>`;

  const dfu = document.getElementById('dfu');
  dfu.innerHTML = `
    <div class="row"><span class="name">Live USB state:</span> <b id="dfu-mode">${esc(d.label)}</b></div>
    <div class="muted" style="margin:.4rem 0 .6rem">${esc(d.next_step)}</div>
    <div class="item"><div class="name">iPhone SE 2020 DFU button steps (from iOS)</div><div class="detail">
      1. Press Volume Up once, then Volume Down once.<br>
      2. Press and hold Side until the screen goes black. Keep holding Side.<br>
      3. Also press and hold Volume Down.<br>
      4. Release Side. Keep holding Volume Down for 5 seconds.<br>
      5. Release Volume Down. The screen stays black. The phone shows 05ac:1227.</div></div>
    <div class="item"><div class="name">From Recovery Mode</div><div class="detail">Hold Side and Volume Down together for 4 seconds, release Side, and keep holding Volume Down for up to 12 seconds. It does not restore or update anything.</div></div>
    <div class="row" style="margin-top:.7rem">
      <button class="act" id="btn-guide">Open graphical DFU guide</button>
      <span class="muted" id="guide-msg">A separate page with countdown, voice and live USB detection.</span>
    </div>
    <div class="detail" style="margin-top:.5rem">The panel only watches sysfs. It never sends <code>ideviceenterrecovery</code>, USB requests or exploit payloads.</div>`;
  document.getElementById('btn-guide').onclick = async () => {
    const r = await fetch('/api/dfu-guide', {method:'POST'}); const j = await r.json();
    if (j.url) { window.open(j.url, '_blank'); document.getElementById('guide-msg').innerHTML = 'Guide page: <a href="' + esc(j.url) + '" target="_blank">' + esc(j.url) + '</a>'; }
    else document.getElementById('guide-msg').textContent = j.error || 'Could not start the guide.';
  };

  const p = s.research.pc_only;
  document.getElementById('exploit').innerHTML = `
    <div class="row"><span class="name">${esc(p.title)}</span>${badge(p.status)}</div>
    ${p.facts.map(f => `<div class="item"><div class="detail">${esc(f)}</div></div>`).join('')}
    <div class="item"><div class="name">Readiness</div><div class="detail">
      Transport source: <code>pc-trigger/xhci_short.c</code> (unverified on hardware). Sequence: <code>pc-trigger/t8030_exploit.c</code> (port of the public T8030 usbliter8 research).<br>
      Module loaded now: ${s.module_loaded ? 'YES — a run is active or a previous run did not unload' : 'no'}.<br>
      Approval needed before any trigger run: it temporarily unbinds the xHCI driver, disconnects other USB devices on that controller and can leave the phone in DFU until reboot. Run it only from the terminal with <code>scripts/pwn.sh</code> after you approve the risk.</div></div>`;

  const a = s.research.path_a, b = s.research.path_b;
  document.getElementById('linux').innerHTML = `
    <div class="row"><span class="name">${esc(a.title)}</span>${badge(a.status)}</div>
    <div class="detail" style="margin:.5rem 0">${esc(a.summary)}</div>${items(a.items)}${sources(a.sources)}`;
  document.getElementById('ios').innerHTML = `
    <div class="row"><span class="name">${esc(b.title)}</span>${badge(b.status)}</div>
    <div class="detail" style="margin:.5rem 0">${esc(b.summary)}</div>${items(b.items)}${sources(b.sources)}`;

  const bk = s.research.backup;
  document.getElementById('backup').innerHTML = `
    <div class="row"><span class="name">Backup and recovery</span>${badge(bk.status)}</div>
    ${bk.items.map(i => `<div class="item"><div class="detail">${esc(i)}</div></div>`).join('')}
    <div class="detail" style="margin-top:.5rem">Details: <code>docs/RECOVERY.md</code>. Backups use libimobiledevice (<code>idevicebackup2</code>); nothing in this panel starts a backup or restore.</div>`;

  const c = s.compatibility, ctrls = s.controllers || [];
  document.getElementById('hw').innerHTML = `
    <div class="row"><span class="name">Controller qualification</span>${badge(c.verdict === 'experimental' ? 'EXPERIMENTAL' : 'UNAVAILABLE')}</div>
    <div class="detail" style="margin:.4rem 0">${esc(c.summary)}</div>
    ${ctrls.length ? ctrls.map(x => `<div class="item"><div class="name">${esc(x.bdf)} · ${esc(x.pci_id)} · driver: ${esc(x.driver || 'none')}</div>
      ${(c.controllers.find(k => k.bdf === x.bdf)||{notes:[]}).notes.map(n => `<div class="detail">${esc(n)}</div>`).join('')}</div>`).join('')
      : '<div class="item"><div class="detail">No PCI xHCI controller in sysfs here. Run the panel on Wimblton with the USB bus visible.</div></div>'}
    <div class="row" style="margin-top:.7rem"><button class="act alt" id="btn-build">Compile check (does not load)</button><span class="muted" id="build-msg"></span></div>
    <div id="build-out"></div>`;
  document.getElementById('btn-build').onclick = async () => {
    document.getElementById('build-msg').textContent = 'compiling...';
    const r = await fetch('/api/build-check', {method:'POST'}); const j = await r.json();
    document.getElementById('build-msg').textContent = '';
    document.getElementById('build-out').innerHTML = `<pre>Payload test: ${j.payload_test && j.payload_test.ok ? 'ok' : 'FAILED'} — ${esc((j.payload_test||{}).output || '')}\nModule: ${j.module && j.module.ok ? 'built' : 'not built'} — ${esc((j.module||{}).output || '')}\nModule loaded: ${esc(j.module_loaded)}</pre>`;
  };

  document.getElementById('logs-list').innerHTML = (s.logs||[]).length ? (s.logs||[]).map(l => `<div class="detail"><code>${esc(l.name)}</code> · ${l.size} bytes · ${esc(l.modified)}</div>`).join('') : '<div class="detail">No logs yet.</div>';

  const cap = s.capabilities || {groups:{}, all:[], total_count:0};
  const cg = cap.groups || {};
  const capCol = (title, list, cls) => `<div class="col"><h3 class="${cls}">${esc(title)} (${(list||[]).length})</h3>${(list||[]).length ? (list||[]).map(it => `<div class="item"><div class="row"><span class="name">${esc(it.name)}</span>${badge(it.status)}</div><div class="detail">${esc(it.detail)}</div><div class="detail">Limit: ${esc(it.limits)}</div></div>`).join('') : '<div class="detail">None today.</div>'}</div>`;
  document.getElementById('caps').innerHTML = `
    <div class="detail" style="margin-bottom:.6rem">${cap.verified_count || 0} of ${cap.total_count || 0} capabilities are physically verified. Everything else is host-only, experimental, awaiting the phone, or blocked. No phone gate is recorded by this panel.</div>
    <div class="split">
      ${capCol('Physically verified', cg.verified, 'okline')}
      ${capCol('Experimental (not proven on hardware)', cg.experimental, 'flagline')}
    </div>
    <div class="split" style="margin-top:.7rem">
      ${capCol('Host development only', cg.host_dev, '')}
      ${capCol('Awaiting physical test', cg.awaiting_phone, 'flagline')}
      ${capCol('Requires RP2350 hardware', cg.hardware_required, '')}
      ${capCol('Unavailable', cg.unavailable, '')}
    </div>`;

  document.getElementById('recovery').innerHTML = (s.recovery || []).map(sec => `
    <div class="rec"><h3>${esc(sec.title)}</h3><ol>${sec.steps.map(st => `<li>${esc(st)}</li>`).join('')}</ol></div>`).join('') + `
    <div class="detail">Full recovery guide: <code>docs/RECOVERY.md</code>. Nothing in this panel restores, updates, erases or triggers the phone.</div>`;

  const g = s.gates;
  document.getElementById('status').innerHTML = `
    ${g.error ? `<div class="warn">${esc(g.error)}</div>` : `
    <div class="detail" style="margin-bottom:.5rem">${esc(g.install_reason)}</div>
    ${g.rows.map(r => `<div class="item"><div class="row"><span class="name">${esc(r.title)}</span>${badge(r.status === 'pass' ? 'VERIFIED' : (r.label || 'PHONE TEST REQUIRED'))}</div>
      <div class="detail">${esc(r.phone_test)}</div></div>`).join('')}
    <div class="detail" style="margin-top:.5rem">Next gate: <b>${esc(g.next || 'none available')}</b>${g.next_test ? ' — ' + esc(g.next_test) : ''}. Record results with <code>se2020-linux record</code>; the install gate stays locked until the five install gates pass.</div>`}`;

  applyNav();
}

function applyNav() {
  for (const [id] of SECTIONS) {
    document.getElementById('sec-' + id).classList.toggle('hidden', current !== 'all' && current !== id);
  }
  nav.querySelectorAll('button').forEach(b => b.classList.toggle('active', b.dataset.id === current));
}

let lastMode = null;
let lastState = null;
let lastSignature = null;
function qualifyResultHtml(q) {
  if (!q) return '';
  return `<div class="item" style="margin-top:.6rem"><div class="name">${q.ok ? 'Qualification finished' : 'Qualification finished with warnings'}</div>
    <div class="detail">Simulated device self-tests: ${esc(q.self_test.passed)}/${esc(q.self_test.total)} · payload test: ${q.payload_test_ok ? 'ok' : 'failed'} · module compile: ${q.module_ok ? 'ok (not loaded)' : 'not built'} · module loaded: ${q.module_loaded ? 'yes' : 'no'}</div>
    <div class="detail">${(q.warnings||[]).length ? 'Warnings: ' + esc(q.warnings.join('; ')) : 'No warnings.'}</div>
    <div class="detail">${q.path ? 'Report: <a href="/api/report?name=' + encodeURIComponent(q.path) + '" target="_blank" rel="noopener"><code>' + esc(q.path) + '</code></a>' : ''}</div></div>`;
}
async function poll() {
  try {
    const r = await fetch('/api/state', {cache:'no-store'});
    const s = await r.json();
    lastState = s;
    if (s.device.mode !== lastMode) {
      lastMode = s.device.mode;
      const sel = document.getElementById('sec-dfu');
      if (sel && current === 'dfu') document.getElementById('sec-dfu').scrollIntoView({behavior:'smooth', block:'nearest'});
    }
    const sig = JSON.stringify([s.device, s.host, s.controllers, s.compatibility, s.gates, s.logs, s.build, s.module_loaded]);
    if (sig !== lastSignature) { lastSignature = sig; render(s); }
  } catch (e) {
    document.getElementById('updated').textContent = 'panel server unreachable';
  }
  setTimeout(poll, 1500);
}
document.getElementById('btn-qualify').addEventListener('click', async () => {
  const btn = document.getElementById('btn-qualify');
  btn.disabled = true; btn.textContent = 'Qualifying...';
  document.getElementById('qualify-msg').textContent = 'Running read-only checks; this can take a few seconds.';
  try {
    const r = await fetch('/api/qualify', {method:'POST'}); const j = await r.json();
    if (j.error) { document.getElementById('qualify-msg').textContent = j.error; }
    else { document.getElementById('qualify-out').innerHTML = qualifyResultHtml(j); document.getElementById('qualify-msg').textContent = ''; }
  } catch (e) { document.getElementById('qualify-msg').textContent = 'Qualification request failed.'; }
  btn.disabled = false; btn.textContent = 'Run one-click qualification (read-only)';
  poll();
});
document.getElementById('btn-log').addEventListener('click', async () => {
  const r = await fetch('/api/save-log', {method:'POST'}); const j = await r.json();
  document.getElementById('log-msg').textContent = j.path ? ('Saved ' + j.path) : (j.error || 'Failed');
  poll();
});
nav.innerHTML = `<button data-id="all" class="active">All</button>` + SECTIONS.map(([id,label]) => `<button data-id="${id}">${label}</button>`).join('');
nav.querySelectorAll('button').forEach(b => b.onclick = () => { current = b.dataset.id; applyNav(); });
poll();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "SE2020Panel/1.0"

    def log_message(self, *args: Any) -> None:
        return

    def _send(self, code: int, body: bytes = b"", ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _json(self, data: Any, code: int = 200) -> None:
        self._send(code, json.dumps(data, default=str).encode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif parsed.path.startswith("/api/state"):
            self._json(build_state())
        elif parsed.path == "/api/report":
            name = parse_qs(parsed.query).get("name", [""])[0]
            text, error = read_report(name)
            if error:
                self._send(404, error.encode("utf-8"), "text/plain; charset=utf-8")
            else:
                self._send(200, text.encode("utf-8"), "text/plain; charset=utf-8")
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/api/save-log"):
            try:
                self._json({"path": save_log()})
            except Exception as exc:
                self._json({"error": str(exc)}, 500)
        elif path.startswith("/api/dfu-guide"):
            self._json(start_guide())
        elif path.startswith("/api/build-check"):
            self._json(run_build_check())
        elif path.startswith("/api/qualify"):
            try:
                self._json(run_qualification_ui())
            except Exception as exc:
                self._json({"error": str(exc)}, 500)
        else:
            self._json({"error": "not found"}, 404)


class Server(ThreadingHTTPServer):
    allow_reuse_address = True


def bind_server(preferred: int, host: str | None = None) -> Server:
    last_error: Exception | None = None
    bind_host = host or PANEL_HOST
    for port in range(preferred, preferred + 30):
        try:
            return Server((bind_host, port), Handler)
        except OSError as exc:
            last_error = exc
    raise SystemExit(f"Could not bind a local port from {preferred} to {preferred + 29}: {last_error}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unified read-only panel for the iPhone SE 2020 project (local web page).")
    parser.add_argument("--port", type=int, default=PANEL_PORT)
    parser.add_argument("--host", default=PANEL_HOST,
                        help="bind address (default 127.0.0.1; use 0.0.0.0 only for a controlled preview)")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args(argv)
    server = bind_server(args.port, args.host)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Project panel: {url}", flush=True)
    should_open = not args.no_open and os.environ.get("SE2020_PANEL_OPEN", "1") != "0"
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
