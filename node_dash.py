#!/usr/bin/env python3
"""NODE: PROTOCOL live terminal dashboard.

Reads the game's Hardware Companions status file (node_status.json, rewritten
every second) and redraws a status panel. Read-only: never touches the game.

Usage:
    python3 node_dash.py                 # auto-find the status file
    python3 node_dash.py --file PATH     # explicit path
    python3 node_dash.py --no-bell       # silence alerts
    python3 node_dash.py --once          # print one frame and exit

Alerts (terminal bell + banner): heat crosses 5.0, new investigation, a trace
gets within 2 hops, monitored state starts, rig throttles or shuts down,
botnet CSI or C2 DI reach their alert thresholds.

Needs only the Python standard library. Ctrl+C to quit.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import sys
import time
from collections import deque

STATUS_NAME = "node_status.json"
CANDIDATES = [
    "/mnt/c/Users/*/AppData/Roaming/Godot/app_userdata/NODE Protocol/" + STATUS_NAME,
    os.path.expanduser("~/.local/share/godot/app_userdata/NODE Protocol/" + STATUS_NAME),
    os.path.expandvars(r"%APPDATA%\Godot\app_userdata\NODE Protocol\\" + STATUS_NAME),
]

HEAT_INVESTIGATION = 5.0  # heat above this starts an automatic federal investigation
STALE_AFTER_S = 5         # file normally refreshes every 1 s

RESET, BOLD, DIM = "\x1b[0m", "\x1b[1m", "\x1b[2m"
RED, GREEN, YELLOW, CYAN, MAGENTA = "\x1b[31m", "\x1b[32m", "\x1b[33m", "\x1b[36m", "\x1b[35m"
BG_RED = "\x1b[41;97m"


def find_status_file() -> str | None:
    for pattern in CANDIDATES:
        hits = sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)
        if hits:
            return hits[0]
    return None


def read_status(path: str) -> dict | None:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None  # mid-rename or game closed: keep the last good frame


def color_for(value: float, warn: float, danger: float) -> str:
    if value >= danger:
        return RED
    if value >= warn:
        return YELLOW
    return GREEN


def bar(value: float, maximum: float, width: int, colour: str, marker: float | None = None) -> str:
    frac = 0.0 if maximum <= 0 else max(0.0, min(1.0, value / maximum))
    filled = round(frac * width)
    cells = ["█"] * filled + ["·"] * (width - filled)
    if marker is not None and maximum > 0:
        idx = min(width - 1, int(marker / maximum * width))
        if idx >= filled:
            cells[idx] = "│"
    return colour + "".join(cells) + RESET


def yes_no(flag: bool, bad: str = "YES") -> str:
    return f"{RED}{BOLD}{bad}{RESET}" if flag else f"{GREEN}no{RESET}"


class Dashboard:
    def __init__(self, path: str, bell: bool) -> None:
        self.path = path
        self.bell = bell
        self.last: dict | None = None
        self.prev: dict | None = None
        self.heat_hist: deque[tuple[float, float]] = deque(maxlen=120)
        self.alerts: deque[str] = deque(maxlen=5)

    # ---- alerts -----------------------------------------------------------
    def check_alerts(self, s: dict) -> None:
        p = self.prev
        self.prev = s
        if p is None:
            return
        new: list[str] = []
        if p.get("heat", 0) < HEAT_INVESTIGATION <= s.get("heat", 0):
            new.append(f"HEAT crossed {HEAT_INVESTIGATION}: federal investigation")
        if s.get("investigations", 0) > p.get("investigations", 0):
            new.append(f"New investigation (now {s['investigations']})")
        hops, phops = s.get("closest_hops", -1), p.get("closest_hops", -1)
        if 0 <= hops <= 2 and (phops < 0 or hops < phops):
            new.append(f"TRACE {hops} hop(s) away: clean logs / failover NOW")
        if s.get("monitored") and not p.get("monitored"):
            new.append("MONITORED state: traces run 1.2x faster")
        if s.get("rig_throttling") and not p.get("rig_throttling"):
            new.append("Rig throttling (thermal)")
        if s.get("rig_shutdown") and not p.get("rig_shutdown"):
            new.append("RIG SHUTDOWN (breaker/thermal)")
        for key, limit_key, label in (("botnet_csi", "botnet_csi_alert_at", "Botnet CSI"),
                                      ("c2_di", "c2_di_seizure_at", "C2 DI (domain seizure risk)")):
            lim = s.get(limit_key)
            if lim is not None and p.get(key, 0) < lim <= s.get(key, 0):
                new.append(f"{label} reached {s[key]:.2f}")
        if new:
            stamp = time.strftime("%H:%M:%S")
            for msg in new:
                self.alerts.appendleft(f"{stamp}  {msg}")
            if self.bell:
                sys.stdout.write("\a")

    def heat_trend(self) -> str:
        if len(self.heat_hist) < 2:
            return ""
        (t0, h0), (t1, h1) = self.heat_hist[0], self.heat_hist[-1]
        if t1 - t0 < 5:
            return ""
        per_min = (h1 - h0) / (t1 - t0) * 60
        if abs(per_min) < 0.005:
            return f"{DIM}steady{RESET}"
        arrow, col = ("▲", RED) if per_min > 0 else ("▼", GREEN)
        return f"{col}{arrow} {per_min:+.3f}/min{RESET}"

    # ---- rendering --------------------------------------------------------
    def render(self, s: dict | None) -> str:
        cols = shutil.get_terminal_size((80, 24)).columns
        w = max(10, min(40, cols - 40))
        out: list[str] = []
        title = " NODE: PROTOCOL // STATUS "
        out.append(f"{BOLD}{CYAN}{title:═^{min(cols, 70)}}{RESET}")

        if s is None:
            out.append(f"{YELLOW}Waiting for {self.path}{RESET}")
            out.append(f"{DIM}Is the game running with System → Hardware Companions on?{RESET}")
            return "\n".join(out)

        age = time.time() - s.get("ts", 0)
        if age > STALE_AFTER_S:
            out.append(f"{BG_RED} STALE {RESET} {YELLOW}last update {int(age)}s ago (game paused/closed?){RESET}")
        else:
            out.append(f"{DIM}live · schema v{s.get('schema', '?')} · {time.strftime('%H:%M:%S')}{RESET}")
        ip = s.get("connected_ip") or "—  (localhost)"
        out.append(f"{BOLD}Connected{RESET}  {CYAN}{ip}{RESET}")
        out.append("")

        # Threat
        heat = float(s.get("heat", 0.0))
        hc = color_for(heat, 3.5, HEAT_INVESTIGATION)
        out.append(f"{BOLD}THREAT{RESET}")
        out.append(f"  Heat       {bar(heat, 10, w, hc, HEAT_INVESTIGATION)} {hc}{heat:5.2f}{RESET}/10  {self.heat_trend()}")
        inv = int(s.get("investigations", 0))
        hops = int(s.get("closest_hops", -1))
        if hops < 0:
            hop_txt = f"{GREEN}no active trace{RESET}"
        else:
            hcol = RED if hops <= 2 else YELLOW
            hop_txt = f"{hcol}{BOLD}closest trace {hops} hop(s) away{RESET}"
        icol = RED if inv else GREEN
        out.append(f"  Traces     {icol}{inv} investigation(s){RESET} · {hop_txt}")
        out.append(f"  Monitored  {yes_no(bool(s.get('monitored')))}")
        out.append(f"  Trust      {MAGENTA}{s.get('trust', 0)}{RESET}")
        out.append("")

        # Money
        price = float(s.get("btc_price_usd", 0.0))
        hot, cold = float(s.get("btc_hot", 0.0)), float(s.get("btc_cold", 0.0))
        total = float(s.get("btc_total", hot + cold))
        taint = float(s.get("btc_taint", 0.0))
        tc = color_for(taint, 0.3, 0.6)
        out.append(f"{BOLD}WALLET{RESET}  {DIM}BTC ${price:,.0f}{RESET}")
        out.append(f"  Hot        {hot:12.8f} BTC  ${hot * price:>10,.2f}  {DIM}(seized on raid){RESET}")
        out.append(f"  Cold       {cold:12.8f} BTC  ${cold * price:>10,.2f}")
        out.append(f"  Total      {BOLD}{total:12.8f} BTC  ${total * price:>10,.2f}{RESET}")
        out.append(f"  Taint      {bar(taint, 1, w, tc)} {tc}{taint * 100:5.1f}%{RESET}")
        out.append("")

        # Rig
        temp = float(s.get("rig_temp_c", 0.0))
        rc = color_for(temp, 70, 85)
        out.append(f"{BOLD}RIG{RESET}")
        out.append(f"  Temp       {bar(temp, 100, w, rc)} {rc}{temp:5.1f}°C{RESET}")
        out.append(f"  Power      {s.get('rig_power_w', 0):.0f} W · throttling {yes_no(bool(s.get('rig_throttling')))}"
                   f" · shutdown {yes_no(bool(s.get('rig_shutdown')))}")

        # Ops (schema v2+)
        if "botnet_bots" in s or "c2_beacons" in s:
            out.append("")
            out.append(f"{BOLD}OPS{RESET}")
            bots, bmax = int(s.get("botnet_bots", 0)), int(s.get("botnet_bots_max", 0))
            csi, csi_at = float(s.get("botnet_csi", 0.0)), float(s.get("botnet_csi_alert_at", 2.0))
            cc = color_for(csi, csi_at * 0.8, csi_at)
            out.append(f"  Botnet     {bots}/{bmax} bots · CSI {cc}{csi:.2f}{RESET} {DIM}(alert at {csi_at}){RESET}")
            beac, online = int(s.get("c2_beacons", 0)), int(s.get("c2_beacons_online", 0))
            di, di_at = float(s.get("c2_di", 0.0)), float(s.get("c2_di_seizure_at", 3.0))
            dc = color_for(di, 2.0, di_at)
            out.append(f"  C2         {online}/{beac} beacons online · DI {bar(di, di_at, max(10, w // 2), dc)} "
                       f"{dc}{di:.2f}{RESET}{DIM}/{di_at}{RESET}")

        out.append("")
        out.append(f"{BOLD}ALERTS{RESET}")
        if self.alerts:
            out.extend(f"  {RED}!{RESET} {a}" for a in self.alerts)
        else:
            out.append(f"  {DIM}none this session{RESET}")
        out.append(f"{DIM}Ctrl+C to quit{RESET}")
        return "\n".join(out)

    def tick(self) -> str:
        s = read_status(self.path)
        if s is not None:
            self.last = s
            self.heat_hist.append((float(s.get("ts", time.time())), float(s.get("heat", 0.0))))
            self.check_alerts(s)
        return self.render(self.last)


def main() -> int:
    ap = argparse.ArgumentParser(description="NODE: PROTOCOL Hardware Companions terminal dashboard")
    ap.add_argument("--file", help="path to node_status.json (auto-detected if omitted)")
    ap.add_argument("--interval", type=float, default=1.0, help="refresh seconds (default 1)")
    ap.add_argument("--no-bell", action="store_true", help="disable terminal bell on alerts")
    ap.add_argument("--once", action="store_true", help="print a single frame and exit")
    args = ap.parse_args()

    path = args.file or find_status_file()
    if not path:
        print("Could not find node_status.json. Pass --file PATH.", file=sys.stderr)
        return 1

    dash = Dashboard(path, bell=not args.no_bell)
    if args.once:
        print(dash.tick())
        return 0

    sys.stdout.write("\x1b[?25l\x1b[2J")  # hide cursor, clear once
    try:
        while True:
            frame = dash.tick()
            # redraw in place: home, clear each line's tail, clear below
            sys.stdout.write("\x1b[H" + frame.replace("\n", "\x1b[K\n") + "\x1b[K\x1b[J")
            sys.stdout.flush()
            time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h" + RESET + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
