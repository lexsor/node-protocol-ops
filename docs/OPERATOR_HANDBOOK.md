# NODE: PROTOCOL: Operator Handbook

*In-depth guide, 2026-11-27. Short version: [Operator Brief](OPERATOR_BRIEF.md). Alias definitions: [Alias Pack](../ALIASES.md). Game mechanics: the official [NODE: PROTOCOL wiki](https://node-protocol.systems/wiki).*

Throughout this guide, **Tested** means confirmed in the game, **Wiki** means from the game's wiki or manual and not yet confirmed, and **Untested** means our own assumption.

---

## Part 1: Ground rules

### 1.1 What the game's terminal can and can't do

| Fact | Status | What it means for you |
|---|---|---|
| One command per line. `;` and `&&` print as text; `\|\|` acts as a pipe | Tested | No chaining. An alias runs exactly one command |
| No variables, no `$X`, no `sh` or `bash` | Tested | Nothing in the game can hold your IP. Typing it, or the PC-side scripts in Part 4, are the only ways |
| An alias is a text swap. Extra words go on the **end** | Tested | An alias with a pipe only works if you type nothing after it |
| An alias can't take a built-in's name (`ps`, `ss`, `ls`, `scan`) | Tested | That's why names like `psx` and `svc` exist |
| Aliases work on remote boxes | Tested | Your toolkit follows you through the chain |
| Aliases don't work at the `msf6 >` prompt | Tested (`sess` failed) | Type Metasploit commands in full |
| Pipe filters: `grep head tail wc sort uniq` | Tested | `tail` on its own fails; use `cat` |
| `grep` searches for **one plain word**. `\|`, `-E` and several `-e` return nothing | Tested | One alias per thing you're looking for |
| `logcleaner --regex "a\|b"` **does** understand `\|`, but only inside double quotes | Tested (runs) | `selx` can clean several markers in one command |
| Log lines from today have a real timestamp in `[...]`. Everything else has random dates | Tested (lb01) | Only `[YYYY-MM-DD HH:MM:SS]` lines and marker lines are yours |

### 1.2 Detection, heat and traces (Wiki)

- **Scan detection:** a host IDS on tier 5+ boxes, and a LAN appliance watching every host on tier 2+ networks that have one. Rough odds per scan type at T4: connect 27%, SYN 11%, null 3%.
- **The aggressive trap:** `-sV`, `-O` and `-p-` together, or `-A`, silently switch to a TCP connect scan (×1.0 detection) even if you asked for `-sS`.
- **A flag** costs +0.15 heat (host IDS) or +0.10 (LAN appliance), opens an investigation against your **exit node**, and writes an `IDS ALERT` line to syslog.
- **Heat:** 3.0 brings jamming, 4.0 relay seizures, 5.0 automatic investigations. Keep it under 5.0.
- **Tampering:** `logcleaner --all`, `--winevt` or `rm` on a log marks the box, and traces through it run 1.5× faster for the rest of the op.
- **Strikes:** leaving a syslog line from an agent kill or exploit when you disconnect gets a strike filed.

---

## Part 2: The alias toolkit by phase

The definitions are in `ALIASES.md`. Here they're grouped by when you use them.

### Route

| Alias | Expands to | Use |
|---|---|---|
| `pclr` | `proxychains --clear` | Start every op from an empty chain |
| `pa <ip>` | `proxychains --add` | Add a hop. The last one added is the exit node |
| `pc` | `proxychains --check` | Before anything noisy. Expired hops break the chain without telling you |
| `pl` | `proxychains --list` | Confirm the order. Should be empty after backout |
| `prm <ip>` | `proxychains --remove` | Peel a hop during backout |
| `panic` | `proxychains --tor` | Trace at 30% speed for about 120 s, +0.05 heat, 10 min cooldown. Disconnect after |

### Recon and research

| Alias | Expands to | Use |
|---|---|---|
| `sn <ip>` | `nmap -sN` | First look. About 5% detection, no versions |
| `syn <ip>` | `nmap -sS` | Full port results, about 20% detection |
| `syv <ip>` | `nmap -sS -sV` | Versions for searchsploit. Never add `-O` or `-p-` |
| `sp <svc> <ver>` | `searchsploit` | The version must match exactly |

### Situational awareness (on the box)

| Alias | Expands to | Use |
|---|---|---|
| `svc` | `systemctl list-units` | Every service (Tested) |
| `svcspl` `svcamp` `svcfb` `svcng` `svcclam` | `svc \| grep -i <word>` | One security agent each: Splunk, Cisco AMP, Filebeat, syslog-ng, ClamAV (systemd Linux only; the manual version worked) |
| `slog` / `alog` | `cat /var/log/syslog` / `auth.log` | Read the box's logs before and after cleanup |
| `ll` / `lt` | `ls -la` / `tree -L 5` | Look around the file system |
| `heat` / `dossier` | `analyze` / `analyze --deep` | Heat and trace status, or the full dossier |
| `decoy <ip>` | `analyze --redirect` | Move the closest trace to a box you have root on. +0.15 heat |

### Exploit and escalate

| Alias | Expands to | Use |
|---|---|---|
| `lp <ip>` / `wp <ip>` | `linpeas` / `winpeas` | Find a privesc path. Run from your own terminal |
| `ke <ip>` / `wke <ip>` | `kexploit` / `winkexploit` | Kernel privesc. **Leaves a syslog marker** (Tested: PwnKit, `sus`) |
| `dbs <ip>` | `sqlmap --dbs -u` | Database recon on web and DB boxes |
| `jpass` | `john /etc/shadow` | Crack local hashes. Passwords get reused everywhere |
| `ws` / `spread` | `worm --scan` / `--spread` | +0.2 heat per try. Botnet ops only |

### Cleanup

| Alias | Expands to | Use |
|---|---|---|
| `lci <ip>` | `logcleaner --ip` | **Main cleaner.** Free, no root, no heat. Use the IP the box actually saw |
| `lc` | `logcleaner --ip YOUR_IP` | Only useful if you've put your real IP in it |
| `selx` | `logcleaner --selective --regex "sus\|IDS\|WARNING\|NOTICE\|splunkd\|ampdaemon\|filebeat\|clamd"` | Every known marker in one command (runs; removal not confirmed yet) |
| `sel <word>` | `logcleaner --selective` | One marker that `selx` doesn't cover |

---

## Part 3: The workflow, recon to disconnect

### Phase 0: Prepare (on your PC)

1. Check heat. If it's above about 3.0, take a low-risk contract or wait for it to decay.
2. Start the dashboard: `python3 node_dash.py`. It alerts on heat crossing 5.0, new investigations and traces within 2 hops.
3. Pick a chain: `python3 tunnel_gen.py` gives 3 random hops from `hops.txt`, in proxychains form.
4. Keep the backout plan to hand: `python3 tunnel_gen.py backout`.

### Phase 1: Route

```
pclr
pa <hop1>
pa <hop2>
pa <hop3>        # exit node: the target will log this one
pc               # every hop must be OK
```

Build the chain **before the first packet** to any target T2 or above. If a scan gets flagged, the investigation opens against your exit node instead of you.

If `pc` shows a FAIL, run `prm` on that hop and add a different one. Don't go ahead on a broken chain.

### Phase 2: Recon and research

```
sn <target>                  # quiet; which ports are open?
syv <target>                 # versions; IDS odds go up from here
sp <service> <version>       # exact version match
```

- **Check for honeypots** (tier 3+ government or corporate boxes): `Service Info: OSs: Windows, Linux`, `Device: honeypot?`, or impossible combinations like IIS with Samba. If you see any of these, walk away.
- Save `-O` and `-p-` for boxes you know aren't watched.

### Phase 3: Exploit (typed in full, no aliases)

```
metasploit
search <service>
use <n>
set RHOSTS <target>
set RPORT <port>
check            # safe: no IDS, no investigation
exploit
sessions -i 1
shell
```

Alternatives: `ssh` with cracked credentials (`jpass`), `dbs` for web and DB boxes. Avoid `hydra`: it always opens an investigation.

### Phase 4: Escalate

```
lp <target>      # Linux: then sudo, or
ke <target>      # kernel exploit; writes a "suspicious memory access" syslog line
wp <target>      # Windows: then runas, or
wke <target>
```

### Phase 5: Go dark

```
svcspl   svcamp   svcfb   svcng   svcclam      # find which agents run here
kill /var/run/<agent>.pid                      # needs root
```

`systemctl stop <unit>` is an option where the wiki lists it, for example `clamav-daemon`. While an agent is alive, traces through the box move faster. Killing one leaves a syslog line, which Phase 7 removes.

Watch for a live analyst on monitored boxes: `w`, `last`, `wall` broadcasts. If one appears while you're doing something loud, finish quickly or leave.

### Phase 6: Objective

`download`, `upload`, `inject`, `delete` or `kill`, as the contract says. Most objectives complete **when you disconnect**, so finish cleanup first.

### Phase 7: Clean the target

```
alog                         # find today's [timestamp] lines: which IP did the box log?
slog                         # find marker lines with no IP
lci <exit hop IP>            # Tested: lb01 logged the exit hop, not you
selx                         # every known marker
sel <word>                   # anything selx missed
alog                         # check again: only background lines should remain
slog
disconnect
```

**Never** use `logcleaner --all` or `rm` on a log. Only background lines should remain after cleanup. Those are the lines with random dates; leave them alone.

### Phase 8: Back out through the chain

Follow `python3 tunnel_gen.py backout`. Every hop logs the box before it, so peel the chain from the exit end:

```
prm <hop3>                   # hop3 leaves the chain...
connect <hop3>               # ...and you reach it through hop1 → hop2
alog
lci <hop2>                   # hop3 saw you as hop2
disconnect

prm <hop2>
connect <hop2>               # through hop1
alog
lci <hop1>
disconnect

prm <hop1>
connect <hop1>               # direct from you
alog
lci <YOUR_IP>
disconnect
```

*Untested:* which IP each hop logs. Read `alog` on every hop and clean whatever today's line shows.

### Phase 9: Verify

```
pl               # empty
heat             # GREEN, no open investigation
dossier          # if anything looks off
```

### Abort procedure (the trace turns red)

1. `panic`, which gives you about 120 s at 30% trace speed.
2. Run `lci <exit hop>` and `selx` on the current box if you have the seconds, then `disconnect`.
3. Back out as in Phase 8 once the trace is gone. Sessions left open on hops get subpoenaed.
4. If the dashboard shows a raid coming: `lockwallet` and `shred --all` (each works once).

---

## Part 4: Where scripting pays off

The game's terminal can't run scripts, so every script here **runs on your PC**. The scripts handle the thinking: read what the game shows you and produce the exact commands to type back. Scores weigh time saved, mistakes prevented, and how well the idea fits what the game allows.

| Rank | Idea | Score | Language in the example |
|---|---|---|---|
| 1 | Log triage | **9/10** | Python, Rust |
| 2 | Op sheet generator | **9/10** | Bash |
| 3 | Recon parser | **8/10** | Bash (awk) |
| 4 | Trace watchdog with an abort coach | **7/10** | Python |
| 5 | Alias pack sync | **7/10** | Bash |
| 6 | Hop health ledger | **6/10** | Python (outline) |
| 7 | Op journal | **5/10** | Bash (outline) |
| 8 | Typing commands into the game for you | **4/10** | Not recommended |
| 9 | Hardware heat light | **3/10** | Rust (outline) |
| 10 | In-game `crontab` | **2/10** | Untested |

### 1. Log triage: 9/10

**Problem:** Phase 7 is where strikes come from. You read 10 to 40 lines by eye, decide which are yours, and type the right `lci` and `sel` commands.

**Script:** paste `alog` and `slog` output in. It prints the commands. It uses the tested rule that today's lines carry a `[YYYY-MM-DD HH:MM:SS]` timestamp, and it flags markers.

```python
#!/usr/bin/env python3
"""Paste `slog` / `alog` output on stdin (Ctrl+D to end); get this box's cleanup commands."""
import re
import sys

LIVE = re.compile(r"^\[(\d{4}-\d{2}-\d{2} [\d:]{8})\] (.*)$")   # today's lines: real timestamp
IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
MARKERS = ["sus", "IDS", "WARNING", "NOTICE", "splunkd", "ampdaemon", "filebeat", "clamd"]

ips, markers, noise = set(), set(), 0
for line in sys.stdin:
    line = line.rstrip()
    found = [m for m in MARKERS if m in line]
    live = LIVE.match(line)
    if live:
        ips.update(IP.findall(live.group(2)))
    elif found:
        markers.update(found)
    elif line:
        noise += 1                      # background lines with random dates: leave them

for ip in sorted(ips):
    print(f"lci {ip}")
if markers:
    print(f"selx                 # matches: {', '.join(sorted(markers))}")
print(f"# {noise} background lines left alone; run alog/slog again to confirm")
```

Tested against your lb01 output, it prints `lci 105.196.101.241`. Add one PwnKit line and it also prints `selx  # matches: sus`.

**Rust version** (same logic, standard library only; not compiled here because Rust isn't installed on this machine):

```rust
use std::collections::BTreeSet;
use std::io::{self, BufRead};

const MARKERS: [&str; 8] = ["sus", "IDS", "WARNING", "NOTICE", "splunkd", "ampdaemon", "filebeat", "clamd"];

fn ips_in(text: &str) -> Vec<String> {
    text.split(|c: char| !(c.is_ascii_digit() || c == '.'))
        .filter(|w| {
            let parts: Vec<&str> = w.split('.').collect();
            parts.len() == 4 && parts.iter().all(|p| p.parse::<u8>().is_ok())
        })
        .map(String::from)
        .collect()
}

fn main() {
    let (mut ips, mut marks, mut noise) = (BTreeSet::new(), BTreeSet::new(), 0);
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        let live = line.starts_with('[') && line.get(20..21) == Some("]"); // "[YYYY-MM-DD HH:MM:SS]"
        let found: Vec<&str> = MARKERS.iter().copied().filter(|m| line.contains(m)).collect();
        if live {
            ips.extend(ips_in(&line[21..]));
        } else if !found.is_empty() {
            marks.extend(found);
        } else if !line.trim().is_empty() {
            noise += 1;
        }
    }
    for ip in &ips { println!("lci {ip}"); }
    if !marks.is_empty() {
        println!("selx                 # matches: {}", marks.into_iter().collect::<Vec<_>>().join(", "));
    }
    println!("# {noise} background lines left alone; run alog/slog again to confirm");
}
```

**Why 9:** it protects the riskiest step, and it's small. The gap to 10 is that it depends on `selx` being confirmed and on knowing every marker word.

### 2. Op sheet generator: 9/10

**Problem:** an op is 30 to 50 commands in a strict order, and the backout order is easy to get wrong when the trace is ticking.

**Script:** target and hops in, a numbered sheet out. You can keep it open in the game's Notepad. `tunnel_gen.py backout` does the backout part already; this covers the whole op. Best long-term home: a new `op` subcommand in `tunnel_gen.py`.

```bash
#!/usr/bin/env bash
# Usage: ./opsheet.sh <target-ip> <hop1> <hop2> [hop3]
set -euo pipefail
(( $# >= 3 )) || { echo "usage: $0 <target> <hop1> <hop2> [hop3]" >&2; exit 1; }
target=$1; shift; hops=("$@")
n=0; step() { n=$((n+1)); printf '\n## %d. %s\n' "$n" "$1"; }

step "Route"
echo "pclr"
for h in "${hops[@]}"; do echo "pa $h"; done
echo "pc"

step "Recon (quiet first)"
printf '%s\n' "sn $target" "syv $target"

step "Clean target (it logs the exit hop: ${hops[-1]})"
printf '%s\n' "alog" "slog" "lci ${hops[-1]}" "selx" "alog" "slog" "disconnect"

step "Back out, exit hop first"
for (( i=${#hops[@]}-1; i>=0; i-- )); do
  if (( i > 0 )); then up=${hops[i-1]}; else up=YOUR_IP; fi
  printf '%s\n' "prm ${hops[i]}" "connect ${hops[i]}" "alog" "lci $up" "disconnect"
done

step "Verify"
printf '%s\n' "pl" "heat"
```

**Why 9:** it removes order mistakes at no risk and reuses what already works. It isn't a 10 because you still type each line yourself.

### 3. Recon parser: 8/10

**Problem:** copying service versions from `syv` output into `sp` by hand, and spotting honeypot tells.

```bash
#!/usr/bin/env bash
# Paste `syv <ip>` output on stdin; get one sp line per versioned service, plus honeypot warnings.
set -euo pipefail
awk '
  /^[0-9]+\/tcp +open/ {
    port=$1; svc=$3; ver=""
    for (i=4; i<=NF; i++) ver = ver (ver ? " " : "") $i
    if (ver != "") printf "sp %s          # %s %s\n", ver, port, svc
    else           printf "# %s %s: no version (was this an sn scan?)\n", port, svc
  }
  /OSs: Windows, Linux|honeypot\?/ { print "# !! HONEYPOT TELL: " $0 " -- walk away" }
'
```

Example output: `sp Apache httpd 2.4.49   # 80/tcp http`, and `# !! HONEYPOT TELL ...` when the mixed-OS line appears. *Untested:* searchsploit may want the short product name (`apache 2.4.49`). If so, add a small lookup table that maps product names to search words.

**Why 8:** a big help on boxes with many services and a real safety net for honeypots. It doesn't cover the other honeypot tell, impossible service combinations; a list of known bad pairs would fix that.

### 4. Trace watchdog with an abort coach: 7/10

**Problem:** `node_dash.py` already beeps, but when the trace turns red you still have to remember the abort steps.

**Script:** an addition to `node_dash.py`. When `closest_hops` is 2 or less, it prints the abort sequence with your real IPs filled in from `last_chain.txt`.

```python
import json
import time
from pathlib import Path

STATUS = Path.home() / ".local/share/godot/app_userdata/NODE Protocol/node_status.json"  # see node_dash.py for Windows paths
CHAIN = Path(__file__).with_name("last_chain.txt")

def exit_hop() -> str:
    for line in CHAIN.read_text().splitlines():
        if line.startswith("tunnel "):
            return line.split()[-1]
    return "<exit hop>"

warned = False
while True:
    s = json.loads(STATUS.read_text())
    close = 0 <= s.get("closest_hops", -1) <= 2
    if close and not warned:
        print(f"\a!! TRACE {s['closest_hops']} HOPS AWAY  heat {s['heat']:.2f}")
        print(f"   panic\n   lci {exit_hop()}\n   selx\n   disconnect")
        warned = True
    elif not close:
        warned = False
    time.sleep(1)
```

**Why 7:** valuable when it fires, but rare, and the dashboard already covers most of it.

### 5. Alias pack sync: 7/10

**Problem:** the game's `/root/.bash_aliases` and `ALIASES.md` drift apart (today `selx` was out of date, and `lc` still said `YOUR_IP`).

**Script:** builds the alias block from `ALIASES.md` with your IP filled in, and diffs it against the game's `alias` output that you paste in.

```bash
#!/usr/bin/env bash
# Usage: ./aliassync.sh <your-ip>       then paste the game's `alias` output, Ctrl+D
set -euo pipefail
me=${1:?your IP}
want=$(grep "^alias " ALIASES.md | sed "s/YOUR_IP/$me/" | sort)
have=$(grep "^alias " | sort)
diff <(echo "$have") <(echo "$want") \
  | sed -n 's/^< /REMOVE or FIX:  /p; s/^> /ADD:            /p' || true
echo "--- full block to paste into nano /root/.bash_aliases ---"
echo "$want"
```

**Why 7:** cheap and prevents a silent kind of failure. It scores lower because you only run it when aliases change.

### 6. Hop health ledger: 6/10

**Idea:** paste `pc` output after each op. The script records which hops passed and which expired in `hops.txt`, and `tunnel_gen.py` stops picking dead hops.

```python
# outline: parse lines like "<ip> ... OK" / "<ip> ... FAIL" (check the real pc output format first)
# hops.json: {ip: {"last_ok": "...", "fails": n}}  -> tunnel_gen.build_chain skips hops with fails >= 2
```

**Why 6:** saves re-exploiting dead hops in the middle of an op, but needs the real `pc` output format first.

### 7. Op journal: 5/10

**Idea:** `./journal.sh "rooted lb1, killed syslog-ng pid 912"` adds a timestamped line to `ops/2026-11-27.md`. It's useful for tracking which boxes still need cleaning and for filling in the "Syslog markers" table.

```bash
#!/usr/bin/env bash
mkdir -p ops && printf -- '- %s %s\n' "$(date +%H:%M:%S)" "$*" >> "ops/$(date +%F).md"
```

**Why 5:** helpful habit, but the game's own Notepad (F1 inserts a timestamp) does most of it.

### 8. Typing commands into the game for you: 4/10

**Idea:** AutoHotkey on Windows, or `xdotool` on Linux, sends the op sheet's lines to the game window.

**Why only 4:** the script can't read the game's output, so it can't react to a `pc` FAIL, an IDS flag or a surprise marker. It would also type into whichever window has focus. That breaks the "look, then act" loop this method depends on. If you try it, limit it to fixed setup sequences like Phase 1.

### 9. Hardware heat light: 3/10

**Idea:** an ESP32 with an LED ring reads `node_status.json` over the network: green below 5, amber 5 to 7, red strobe above 7. The wiki suggests it as a Hardware Companions build. Rust on ESP32 (`esp-hal`) is a fun project.

**Why 3:** fun, but `node_dash.py` already gives the same information on screen.

### 10. In-game `crontab`: 2/10

`crontab` is the one untested scripting route in `SCRIPTING_TESTS.md`. Even if it works, it could only repeat single commands. Anything it ran on a target would happen while you weren't watching. Test it on your own box only, out of curiosity.

---

## Part 5: Open tests

| # | Test | How | Changes what |
|---|---|---|---|
| 1 | `selx` removes only matching lines | `slog` → `selx` → `slog` on a box with a marker | Confirms Phase 7 |
| 2 | Which IP each hop logs | `alog` on each hop during backout | Confirms Phase 8 |
| 3 | `prm` keeps the other hops in order | `prm` one hop → `pl` | Confirms Phase 8 |
| 4 | A LAN machine as a hop | `pa <10.x ip>` | `tunnel_gen.py` private-IP block |
| 5 | What causes `WARNING` and `NOTICE` | Paste the full lines | Syslog markers table, `selx` precision |
| 6 | Agent aliases `svcspl` … `svcclam` | Run each on a monitored LAN box | Phase 5 |
| 7 | Log triage parser vs. real marker lines | Paste output from a box with markers | Script 1 |
