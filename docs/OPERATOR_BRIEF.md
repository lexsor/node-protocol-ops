# NODE: PROTOCOL: Operator Brief

*Executive summary, 2026-11-27. The full detail is in the [Operator Handbook](OPERATOR_HANDBOOK.md). Alias definitions: [Alias Pack](../ALIASES.md).*

## The method in one line

**Route first, look quietly, touch only what the contract needs, clean every box you passed through, then leave.**

## Why this way

| Risk | What causes it | What we do instead |
|---|---|---|
| A trace starts at T2+ | Loud scans: `nmap -A`, or `-sV -O -p-` together, which force a TCP connect scan | `sn` (null scan, about 5% detection), then `syv` (stealth with versions) |
| The trace leads home | Connecting directly, or a hop that expired | A 2 to 3 hop proxychain, checked with `pc` before any noise |
| A strike or tamper report | Log lines left behind, or wiping whole logs | Remove only your own lines with `lci` and `selx`. Never `--all`, never `rm` |
| A federal raid | Heat over 5.0 plus a trace that completes | Watch `heat`. `panic` (Tor) and disconnect when the trace turns red |

## The flow

| # | Phase | Commands (aliases) | Done when |
|---|---|---|---|
| 0 | Prepare at home | `python3 tunnel_gen.py`, `node_dash.py` | Chain picked, heat low |
| 1 | Route | `pclr` → `pa` ×3 → `pc` | Every hop shows OK |
| 2 | Recon | `sn` → `syv` → `sp` | An exploit matches the exact version |
| 3 | Exploit | `metasploit`, typed in full (aliases don't work at `msf6 >`) | Session open |
| 4 | Escalate | `lp` / `ke` (Linux), `wp` / `wke` (Windows) | Root or Administrator |
| 5 | Go dark | `svcspl`, `svcamp`, `svcfb`, `svcng`, `svcclam` → stop the agent | No security agent is reporting |
| 6 | Objective | Contract-specific | Objective met |
| 7 | Clean target | `slog`/`alog` → `lci <exit hop>` → `selx` → `slog` again | Only background lines remain |
| 8 | Back out | `python3 tunnel_gen.py backout`: peel each hop, exit hop first | `pl` is empty |
| 9 | Verify | `heat`, `dossier` | GREEN, no open investigation |

## What testing has shown (2026-11-27)

- **The target logs the exit hop, not you.** On lb01 the only new line named hop `105.196.101.241`. Cleaning your own IP there finds nothing, so clean the exit hop's IP.
- **There is no real shell.** One command per line, no variables, no `;` or `&&`. Aliases with pipes are all the in-game scripting there is.
- **The game's `grep` searches for one plain word only.** `logcleaner --regex` understands `|` when the pattern is in double quotes, so `selx` can match several markers in one pass.
- **Aliases work on remote boxes** as well as on your own.

## Still open

1. Does `selx` remove only the matching lines?
2. Does each hop log only the box just before it in the chain?
3. Does `prm` keep the other hops in order?
4. Will the game accept a LAN machine as a hop?
5. What actions cause the `WARNING` and `NOTICE` lines?

## Where scripting pays off

All real scripting has to run on your PC, because the game's terminal has none. Ranked ideas with examples are in the handbook. The top three:

| Rank | Idea | Why |
|---|---|---|
| **9/10** | Log triage: paste `slog`/`alog` output, get the exact `lci`/`selx` commands | Takes the guesswork out of the step where mistakes cause strikes |
| **9/10** | Op sheet generator: target + hops in, numbered command list out | Builds on `tunnel_gen.py`; no steps missed under pressure |
| **8/10** | Recon parser: paste `syv` output, get `sp` lines and honeypot warnings | Saves retyping versions; catches honeypots before you touch them |
