#!/usr/bin/env python3
"""NODE: PROTOCOL tunnel randomizer.

Keeps a list of your hop IPs in hops.txt and prints a `tunnel ...` command
with 2-3 of them in a random order, ready to paste into the game terminal.
The wiki puts the sweet spot at 2-3 hops: every extra hop is one more box
that logs you and has to be cleaned on the way out.

Usage:
    python3 tunnel_gen.py me 1.2.3.4         # save your own IP (used in cleanup commands)
    python3 tunnel_gen.py                    # 3 random hops
    python3 tunnel_gen.py -n 2               # 2 random hops
    python3 tunnel_gen.py --exit 91.44.74.105  # pin the last (exit) hop
    python3 tunnel_gen.py --copy             # also copy to the Windows clipboard
    python3 tunnel_gen.py add 1.2.3.4 5.6.7.8 --note "cisco, cracked"
    python3 tunnel_gen.py rm 1.2.3.4
    python3 tunnel_gen.py list
    python3 tunnel_gen.py import proxychain_recon.txt   # pull IPs from a 'tunnel ...' line
    python3 tunnel_gen.py last               # show the last chain and its cleanup order
    python3 tunnel_gen.py clean [-c]         # logcleaner commands for the target of the last chain
    python3 tunnel_gen.py backout -m splunkd -m clamd   # full reverse-walk cleanup plan

Standard library only.
"""
from __future__ import annotations

import argparse
import ipaddress
import random
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOPS_FILE = HERE / "hops.txt"
LAST_FILE = HERE / "last_chain.txt"
ME_FILE = HERE / "me.txt"
MAX_HOPS = 20  # proxychains cap; assumed to apply to tunnel too
MIN_HOPS, SWEET_HOPS = 2, 3  # wiki: 2-3 hops is the sweet spot
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


# ---- storage ---------------------------------------------------------------
def load_hops() -> dict[str, str]:
    """Return {ip: note} in file order."""
    hops: dict[str, str] = {}
    if not HOPS_FILE.exists():
        return hops
    for line in HOPS_FILE.read_text(encoding="utf-8").splitlines():
        body, _, note = line.partition("#")
        ip = body.strip()
        if ip:
            hops[ip] = note.strip()
    return hops


def save_hops(hops: dict[str, str]) -> None:
    lines = ["# NODE: PROTOCOL hop list: one IP per line, '# note' optional"]
    lines += [f"{ip:<16} # {note}" if note else ip for ip, note in hops.items()]
    HOPS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def valid_ip(text: str) -> bool:
    try:
        addr = ipaddress.IPv4Address(text)
    except ValueError:
        return False
    return not addr.is_private  # LAN nodes (10.x, 192.168.x) can't be hops


# ---- commands --------------------------------------------------------------
def cmd_add(ips: list[str], note: str) -> int:
    hops = load_hops()
    added = 0
    for ip in ips:
        if not valid_ip(ip):
            print(f"skip {ip}: not a public IPv4 (LAN addresses can't be hops)")
            continue
        if ip in hops:
            print(f"skip {ip}: already in list")
            continue
        hops[ip] = note
        added += 1
    save_hops(hops)
    print(f"added {added}; {len(hops)} hop(s) in {HOPS_FILE.name}")
    return 0


def cmd_rm(ips: list[str]) -> int:
    hops = load_hops()
    for ip in ips:
        if hops.pop(ip, None) is None and ip not in hops:
            print(f"{ip} was not in the list")
        else:
            print(f"removed {ip}")
    save_hops(hops)
    print(f"{len(hops)} hop(s) left")
    return 0


def cmd_list() -> int:
    hops = load_hops()
    if not hops:
        print(f"No hops yet. Add some: python3 {Path(__file__).name} add <ip> ...")
        return 0
    for i, (ip, note) in enumerate(hops.items(), 1):
        print(f"{i:>3}. {ip:<16} {note}")
    return 0


def cmd_import(path: str) -> int:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    found: list[str] = []
    for line in text.splitlines():
        if line.strip().startswith("tunnel "):
            found += IP_RE.findall(line)
    if not found:
        print("No 'tunnel ...' line found in that file.")
        return 1
    # label each IP with its hostname from the scan listing, when present
    names = dict(re.findall(r"^\s*((?:\d{1,3}\.){3}\d{1,3})\s+(\S+)\s+Tier", text, re.M))
    hops = load_hops()
    before = len(hops)
    for ip in found:
        if valid_ip(ip) and ip not in hops:
            hops[ip] = names.get(ip, "imported")
    save_hops(hops)
    print(f"imported {len(hops) - before}; {len(hops)} hop(s) in {HOPS_FILE.name}")
    return 0


def build_chain(hops: list[str], count: int | None, exit_ip: str | None, rng: random.Random) -> list[str]:
    pool = [ip for ip in hops if ip != exit_ip]
    want = SWEET_HOPS if count is None else count
    if exit_ip:
        want -= 1
    want = max(0, min(want, len(pool)))
    chain = rng.sample(pool, want)
    if exit_ip:
        chain.append(exit_ip)
    return chain


def copy_to_clipboard(text: str) -> bool:
    for tool in ("clip.exe", "wl-copy", "xclip"):
        exe = shutil.which(tool)
        if not exe:
            continue
        args = [exe] + (["-selection", "clipboard"] if tool == "xclip" else [])
        try:
            subprocess.run(args, input=text.encode("utf-8"), check=True)
            return True
        except (OSError, subprocess.CalledProcessError):
            continue
    return False


def cmd_gen(count: int | None, exit_ip: str | None, copy: bool, seed: int | None, force: bool) -> int:
    hops = load_hops()
    if not hops:
        print(f"No hops yet. Run: python3 {Path(__file__).name} import proxychain_recon.txt")
        return 1
    if exit_ip and exit_ip not in hops:
        print(f"--exit {exit_ip} is not in your hop list.")
        return 1
    if count is not None and count < 1:
        print("-n must be at least 1.")
        return 1
    if count is not None and count > SWEET_HOPS and not force:
        print(f"-n {count} is above the {MIN_HOPS}-{SWEET_HOPS} sweet spot; every hop is another box to clean.")
        print("Add --force if you really want it.")
        return 1

    chain = build_chain(list(hops), count, exit_ip, random.Random(seed))
    command = "tunnel " + " ".join(chain)
    cleanup = list(reversed(chain))
    clean_cmd = logcleaner_cmd(chain[-1])

    print("proxychains --clear")
    for ip in chain:
        print(f"proxychains --add {ip}")
    print("proxychains --check")
    print(f"# or as one line (no --check/--remove/--tor; use 'backout --tunnel'): {command}")
    print()
    print(f"{len(chain)} hop(s): entry {chain[0]} -> exit {chain[-1]}")
    if len(chain) < MIN_HOPS:
        print(f"WARNING: fewer than {MIN_HOPS} hops; add more to hops.txt.")
    if len(chain) > MAX_HOPS:
        print(f"WARNING: more than {MAX_HOPS} hops; the game may refuse it.")
    print("Hop cleanup order (exit first): " + " ".join(cleanup))
    print("When you're done: python3 tunnel_gen.py backout   (add -m <word> for syslog markers)")

    LAST_FILE.write_text(
        f"{datetime.now().isoformat(timespec='seconds')}\n{command}\n{clean_cmd}\n"
        f"cleanup: {' '.join(cleanup)}\n",
        encoding="utf-8",
    )
    if copy:
        print("Copied to clipboard." if copy_to_clipboard(command) else "Clipboard tool not found; copy it by hand.")
    return 0


def logcleaner_cmd(exit_ip: str) -> str:
    return f"logcleaner --ip {exit_ip}"


def my_ip() -> str:
    if ME_FILE.exists():
        ip = ME_FILE.read_text(encoding="utf-8").strip()
        if ip:
            return ip
    return "YOUR_IP"


def cmd_me(ip: str | None) -> int:
    if ip is None:
        print(my_ip())
        return 0
    try:
        ipaddress.IPv4Address(ip)
    except ValueError:
        print(f"{ip} is not an IPv4 address.")
        return 1
    ME_FILE.write_text(ip + "\n", encoding="utf-8")
    print(f"saved {ip} to {ME_FILE.name}")
    return 0


def box_cleanup(upstream: str, me: str, markers: list[str], scrub_syslog: bool) -> list[str]:
    """Commands to run on one box before leaving it. `upstream` is the address that box saw you as."""
    lines: list[str] = []
    if scrub_syslog:
        lines.append("cat /var/log/syslog                   # lines with no IP: privesc, agent/clamd kills, IDS ALERT")
        lines += [f"logcleaner --selective {m}" for m in markers]
        if not markers:
            lines.append("logcleaner --selective <marker>       # for each line that doesn't name an IP")
    lines.append(f"logcleaner --ip {me:<21} # free, no heat; the wiki's default on every box")
    if upstream != me:
        lines.append(f"logcleaner --ip {upstream:<21} # the address this box actually saw")
    lines.append("disconnect")
    return lines


def cmd_backout(markers: list[str], copy: bool, use_proxychains: bool) -> int:
    chain = last_chain()
    if not chain:
        print("No chain generated yet.")
        return 1
    me = my_ip()
    out: list[str] = []
    route = " -> ".join(["you"] + chain + ["target"])
    out.append(f"# BACKOUT  {route}")
    if me == "YOUR_IP":
        out.append("# (save your IP first: python3 tunnel_gen.py me <ip>)")
    out.append("")
    out.append("# 0. On the target, still connected through the full chain")
    out += box_cleanup(chain[-1], me, markers, scrub_syslog=True)
    # peel hops from the exit back to the entry; each cleanup connection rides the hops still upstream
    for i in range(len(chain) - 1, -1, -1):
        hop = chain[i]
        upstream = chain[i - 1] if i > 0 else me
        via = " -> ".join(chain[:i]) if i > 0 else "direct from you"
        out.append("")
        out.append(f"# {len(chain) - i}. Peel hop {hop}  (connect via: {via})")
        if use_proxychains:
            out.append(f"proxychains --remove {hop}")
        else:
            # tunnel has no --remove: clear it and rebuild with the hops still upstream
            out.append("tunnel --clear")
            if i > 0:
                out.append("tunnel " + " ".join(chain[:i]))
        out.append(f"connect {hop}")
        out += box_cleanup(upstream, me, [], scrub_syslog=False)
    out.append("")
    out.append("# Finish")
    out.append(("proxychains --list" if use_proxychains else "tunnel --list").ljust(38) + "# should be empty")
    out.append("analyze                               # GREEN, no open investigation")
    text = "\n".join(out)
    print(text)
    if copy:
        print("Copied to clipboard." if copy_to_clipboard(text) else "Clipboard tool not found; copy it by hand.")
    return 0


def last_chain() -> list[str] | None:
    if not LAST_FILE.exists():
        return None
    for line in LAST_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("tunnel "):
            return line.split()[1:]
    return None


def cmd_last() -> int:
    if not LAST_FILE.exists():
        print("No chain generated yet.")
        return 1
    print(LAST_FILE.read_text(encoding="utf-8"), end="")
    return 0


def cmd_clean(copy: bool) -> int:
    chain = last_chain()
    if not chain:
        print("No chain generated yet.")
        return 1
    clean_cmd = "\n".join(box_cleanup(chain[-1], my_ip(), [], scrub_syslog=False)[:-1])
    print(clean_cmd)
    if copy:
        print("Copied to clipboard." if copy_to_clipboard(clean_cmd) else "Clipboard tool not found; copy it by hand.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Randomize a NODE: PROTOCOL tunnel command from your hop list.")
    ap.add_argument("-n", "--count", type=int, help=f"use this many random hops (default: {SWEET_HOPS})")
    ap.add_argument("--force", action="store_true", help=f"allow more than {SWEET_HOPS} hops")
    ap.add_argument("--exit", dest="exit_ip", help="always end the chain on this hop")
    ap.add_argument("-c", "--copy", action="store_true", help="copy the command to the clipboard")
    ap.add_argument("--seed", type=int, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd")
    p_add = sub.add_parser("add", help="add hop IPs")
    p_add.add_argument("ips", nargs="+")
    p_add.add_argument("--note", default="", help="label stored next to the IPs")
    p_rm = sub.add_parser("rm", help="remove hop IPs")
    p_rm.add_argument("ips", nargs="+")
    sub.add_parser("list", help="show the hop list")
    p_imp = sub.add_parser("import", help="add the IPs from a 'tunnel ...' line in a text file")
    p_imp.add_argument("file")
    sub.add_parser("last", help="show the last generated chain")
    p_me = sub.add_parser("me", help="save (or show) your own IP")
    p_me.add_argument("ip", nargs="?")
    p_bo = sub.add_parser("backout", help="print the full reverse-walk cleanup plan for the last chain")
    p_bo.add_argument("-m", "--marker", action="append", default=[], help="syslog word to clear with --selective (repeatable)")
    p_bo.add_argument("-c", "--copy", dest="bo_copy", action="store_true", help="copy the plan to the clipboard")
    p_bo.add_argument("--tunnel", action="store_true", help="plan for a chain built with tunnel instead of proxychains")
    p_clean = sub.add_parser("clean", help="print the logcleaner command for the last chain's exit hop")
    p_clean.add_argument("-c", "--copy", dest="clean_copy", action="store_true", help="copy it to the clipboard")
    args = ap.parse_args()

    if args.cmd == "add":
        return cmd_add(args.ips, args.note)
    if args.cmd == "rm":
        return cmd_rm(args.ips)
    if args.cmd == "list":
        return cmd_list()
    if args.cmd == "import":
        return cmd_import(args.file)
    if args.cmd == "last":
        return cmd_last()
    if args.cmd == "me":
        return cmd_me(args.ip)
    if args.cmd == "backout":
        return cmd_backout(args.marker, args.bo_copy, not args.tunnel)
    if args.cmd == "clean":
        return cmd_clean(args.clean_copy)
    return cmd_gen(args.count, args.exit_ip, args.copy, args.seed, args.force)


if __name__ == "__main__":
    sys.exit(main())
