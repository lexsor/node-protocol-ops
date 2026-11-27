# NODE: PROTOCOL Alias Pack

> Full workflow and scripting guide: [Operator Handbook](docs/OPERATOR_HANDBOOK.md) · one-page summary: [Operator Brief](docs/OPERATOR_BRIEF.md)

## How aliases work in this game

These rules come from tests in the game, recorded in `SCRIPTING_TESTS.md`:

- An alias is a plain text swap. Anything you type after the alias name is added to the **end** of the command (`t3 hello` printed `first: hello`).
- There is no `;`, `&&` or `||`, so an alias can only run **one** command.
- The game's `grep` matches one plain word only. `|` between words, `-E` and repeated `-e` all return nothing (tested 2026-11-27). `-i` and quotes around a single word both work. `logcleaner --regex` is different: it does understand `|`.
- An alias can't take the name of a built-in command. Avoid `scan`, `ss`, `sh`, `ls` and the like.
- Because extra words go on the end, a pipe only makes sense when you add nothing after the alias. `alias x='nmap -sN | grep open'` breaks when you type `x 10.0.0.5`, because the IP lands after `grep open` (`nmap -sN | grep open 10.0.0.5`).

**To install:** run `nano /root/.bash_aliases`, paste the block below, then save. If the file uses a different format, match what `cat /root/.bash_aliases` shows. Replace `YOUR_IP` with your own IP, since the game has no variables.

```
alias sn='nmap -sN'
alias syn='nmap -sS'
alias syv='nmap -sS -sV'
alias sp='searchsploit'
alias lc='logcleaner --ip YOUR_IP'
alias lci='logcleaner --ip'
alias sel='logcleaner --selective'
alias slog='cat /var/log/syslog'
alias alog='cat /var/log/auth.log'
alias heat='analyze'
alias dossier='analyze --deep'
alias decoy='analyze --redirect'
alias pa='proxychains --add'
alias prm='proxychains --remove'
alias pl='proxychains --list'
alias pc='proxychains --check'
alias pclr='proxychains --clear'
alias selx='logcleaner --selective --regex "sus|IDS|WARNING|NOTICE|splunkd|ampdaemon|filebeat|clamd"'
alias panic='proxychains --tor'
alias svc='systemctl list-units'
alias svcspl='systemctl list-units | grep -i splunk'
alias svcamp='systemctl list-units | grep -i amp'
alias svcfb='systemctl list-units | grep -i filebeat'
alias svcng='systemctl list-units | grep -i syslog-ng'
alias svcclam='systemctl list-units | grep -i clam'
alias lp='linpeas'
alias wp='winpeas'
alias ke='kexploit'
alias wke='winkexploit'
alias ws='worm --scan'
alias spread='worm --spread'
alias dbs='sqlmap --dbs -u'
alias jpass='john /etc/shadow'
alias ll='ls -la'
alias lt='tree -L 5'
```

## What each one is for

| Alias | Usage | Notes |
|---|---|---|
| `sn` | `sn 10.0.0.5` | Null scan. About 5% chance of tripping intrusion detection, takes twice as long, and returns no versions. |
| `syn` | `syn 10.0.0.5` | Stealth scan. About 20% chance of tripping intrusion detection, and returns full results. |
| `syv` | `syv 10.0.0.5` | Stealth scan with versions, the second step after `sn`. Never add `-O` or `-p-`: all three together switch to a loud connect scan. |
| `sp` | `sp apache 2.4.49` | The version has to match exactly. |
| `lc` | `lc` | Run it on the target and on every proxy hop, working backwards through the chain. Never use `--all`. |
| `lci` | `lci 46.197.145.230` | Clear a specific address, such as the hop the box saw you as. `python3 tunnel_gen.py backout` prints which one for each box. |
| `slog` / `alog` | `slog` | Read syslog / auth.log before you disconnect. Look for lines with no IP in them. (`tail` on its own doesn't work in the game, so these use `cat`.) |
| `selx` | `selx` | **Runs without error** (2026-11-27). The pattern must be in double quotes inside the alias; without quotes the game reads each `|` as a pipe (`Error: unknown pipe filter 'clamd'`). Not yet confirmed that it removes the matching lines; check with `slog`. |
| `svc` | `svc` | **Works** (2026-11-27). Lists every systemd unit on the box. Only on systemd Linux; on FreeBSD use `service -e`, on AIX `lssrc -a`. |
| `svcspl` / `svcamp` / `svcfb` / `svcng` / `svcclam` | `svcng` | **Not tested yet** (`svc \| grep -i syslog-ng` typed by hand worked 2026-11-27). One per agent: Splunk, Cisco AMP, Filebeat, syslog-ng, ClamAV. The game's `grep` takes one plain word only, so there's no single alias for all of them. Type nothing after them. Shows the unit name, so you can `systemctl stop <unit>`. Systemd Linux only; on FreeBSD or AIX use `ps \| grep -i <name>`. Killing or stopping an agent leaves a syslog line, so run `selx` before you disconnect. |
| `jpass` / `ll` / `lt` | `jpass` | Your own additions: crack `/etc/shadow` with john, long file listing, file tree 5 levels deep. |
| `sel` | `sel splunkd` | Removes syslog lines that `--ip` misses, such as agent or clamd kills and IDS ALERT lines. Leaving one when you disconnect gets a strike filed. |
| `heat` / `dossier` | `heat` | Keep heat below 5.0. |
| `decoy` | `decoy 10.0.0.9` | Needs root on the decoy and adds 0.15 heat. |
| `pa` / `pc` | `pa 10.0.0.1`, then `pc` | Always run a check before noisy work. Keep it to 2 or 3 hops. |
| `prm` / `pclr` | `prm 46.197.145.230` | Remove the exit hop before you connect to it to clean it (see the backout plan). `pclr` drops every hop. |
| `panic` | `panic` | Tor: the trace slows to 30% for about 120 seconds, with a 10-minute cooldown. Disconnect after using it. |
| `lp` / `wp` / `ke` / `wke` | `lp 10.0.0.5` | Run these from your own terminal against the IP. |
| `dbs` | `dbs 10.0.0.5` | `-u` is last, so the IP lands in the right place. |

## Syslog markers that `--ip` misses

These lines contain no IP, so `logcleaner --ip` leaves them. Clear them with `sel <word>` before you disconnect.

| What you did | Line in `/var/log/syslog` | `sel` word | Tested |
|---|---|---|---|
| Kernel privesc (CVE-2021-4034 PwnKit payload) | `kernel: suspicious memory access from pid 6340 -- CVE-2021-4034 payload executed` | `sus` | Yes, 2026-11-27 |
| Killed a security agent | *(not seen yet)* | `splunkd` / `ampdaemon` / `filebeat` / `syslog-ng`? | No |
| Killed clamd | *(not seen yet)* | `clamd`? | No |
| *(you saw it, details not recorded)* | a line tagged `WARNING` (all caps) | `WARNING` | Spotted 2026-11-27; `selx` not yet checked on it |
| *(you saw it, details not recorded)* | a line tagged `NOTICE` (all caps assumed) | `NOTICE` | Spotted 2026-11-27; `selx` not yet checked on it |
| Scan flagged by IDS | *(not seen yet)* | `IDS`? | No |

The privesc exploit also writes a line, not only agent kills. After any root escalation, check `slog`.

**Tested 2026-11-27:** aliases work on remote boxes too (`alog`/`slog` ran on lb01 through a chain).

**Not tested yet:**
- Whether `selx` removes the matching lines and leaves the rest of syslog in place (it runs without error; the result hasn't been checked).
- Never use a pattern that can match an empty line (like `(sus)?`). It could wipe the whole syslog, which may count as tampering.
- Whether a very short `sel` word removes harmless lines too, and whether that counts as tampering.
- Whether any alias works inside the `msf6 >` prompt. `sess` (`sessions -i 1`) did not work and was removed on 2026-11-27, so probably not.
