---
title: "NODE: PROTOCOL Operator Docs"
---

# NODE: PROTOCOL Operator Docs

A player's field guide for the hacking sim *NODE: PROTOCOL*: quiet recon, proxy chains, cleanup and backing out without leaving a trace. Everything here is about the game; all IPs are in-game addresses.

| Document | What it is |
|---|---|
| [Operator Brief](docs/OPERATOR_BRIEF.md) | One-page executive summary of the method and workflow |
| [Operator Handbook](docs/OPERATOR_HANDBOOK.md) | In-depth guide: every alias, the full recon-to-disconnect workflow, and ranked scripting ideas with examples |
| [Alias Pack](ALIASES.md) | The `.bash_aliases` block to paste into the game, with usage notes |

## Helper scripts (run on your PC, not in the game)

- [`tunnel_gen.py`](https://github.com/lexsor/node-protocol-ops/blob/main/tunnel_gen.py): random 2–3 hop proxy chains and a step-by-step backout plan. Reads hop IPs from a `hops.txt` you create yourself (one IP per line).
- [`node_dash.py`](https://github.com/lexsor/node-protocol-ops/blob/main/node_dash.py): terminal dashboard for heat, traces and investigations from the game's status file.

Game mechanics come from the official [NODE: PROTOCOL wiki](https://node-protocol.systems/wiki). This is an unofficial fan guide.
