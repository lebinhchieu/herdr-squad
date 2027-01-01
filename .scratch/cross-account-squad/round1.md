# Squad across three accounts: round 1

:::tip{title="Answer"}
Accept the three picks and I can build. Messages already cross accounts; what is missing is **starting** agents on different accounts and **keeping** them there.
:::

:::svg{title="How a message crosses accounts" caption="Run on 2027-01-01 with a throwaway Haiku session. The reply direction was not tested: that session had no squad hook."}
<svg viewBox="0 0 640 110"><text x="0" y="14" font-size="12" text-anchor="start" font-weight="600" style="fill:var(--text-base)">Tested today: account 3 to account 2</text><rect x="0" y="26" width="185" height="74" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="10" y="43" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">AGENT ON C3</text><rect x="4" y="52" width="177" height="20" rx="4" style="fill:var(--c-danger-bg)"/><text x="10" y="66" font-size="12" style="fill:var(--c-danger-text)">SendMessage</text><text x="175" y="66" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-danger-text)">fails</text><rect x="4" y="74" width="177" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="10" y="88" font-size="12" style="fill:var(--c-info-text)">squad hook</text><text x="175" y="88" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">takes over</text><line x1="187" y1="62" x2="222" y2="62" style="stroke:var(--text-muted)" stroke-width="2"/><polygon points="228,62 220,57 220,67" style="fill:var(--text-muted)"/><rect x="230" y="26" width="180" height="74" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="240" y="43" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">HERDR</text><rect x="234" y="52" width="172" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="240" y="66" font-size="12" style="fill:var(--c-info-text)">types into</text><text x="400" y="66" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">the pane</text><rect x="234" y="74" width="172" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="240" y="88" font-size="12" style="fill:var(--c-info-text)">first line</text><text x="400" y="88" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">who sent it</text><line x1="412" y1="62" x2="447" y2="62" style="stroke:var(--text-muted)" stroke-width="2"/><polygon points="453,62 445,57 445,67" style="fill:var(--text-muted)"/><rect x="455" y="26" width="185" height="74" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="465" y="43" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">AGENT ON C2</text><rect x="459" y="52" width="177" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="465" y="66" font-size="12" style="fill:var(--c-success-text)">got it</text><text x="630" y="66" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">yes</text><rect x="459" y="74" width="177" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="465" y="88" font-size="12" style="fill:var(--c-success-text)">took it for you</text><text x="630" y="88" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">no</text></svg>
:::


:::info{title="How to read the chips"}
- :chip[Business]{purple} what users, the spec or the requirement expects
- :chip[Technical]{info} design, data, code, contract
- :chip[Process]{gray} how the team works
- :chip[Accounts]{teal} the launchers c1 / c2 / c3 and cautoswitch
- :chip[Spawn]{teal} squad-spawn and squad-respawn, which start each agent
:::

:::question{id="r1-q1" title="1 Which accounts a squad may use"}
**Category:** :chip[Business]{purple} :chip[Accounts]{teal}

**Context:** c1 is a Team plan, c2 and c3 are Pro. In a mixed team, one project's code and messages pass through all the accounts it may use. Auto-switch can already move a whole team between them.

| Account | Plan | 5h used | Week used |
|---|---|---|---|
| c1 | Team | 15% | 51% |
| c2 | Pro | 0% | 35% |
| c3 | Pro | 2% | 12% |

*Read on 2027-01-01, about 10:15.*

**Question:** Does each squad get its own list of allowed accounts, and stay on one account until you write that list?

:::option{title="A list per squad, off until you write it" rec}
For example `accounts: 2 3` in one squad. Other squads work as today.

**Risk:** one line to write per squad. **Undo:** delete the line.
:::
:::option{title="All three accounts for every squad"}
No setup, but client work may reach an account you did not mean to use.
:::
:::option{title="Only c2 and c3, for every squad"}
Keeps the Team plan out, but gives up its quota.
:::
:::

:::question{id="r1-q2" title="2 Who picks the account of a new agent"}
**Category:** :chip[Technical]{info} :chip[Spawn]{teal} :chip[Accounts]{teal}

**Context:** Today every new pane starts on the default account of its herdr workspace. `cautoswitch` already has a rule for the best account: the most weekly quota left per hour until the reset.

:::svg{title="Who runs where" caption="Illustrative, if all three accounts are allowed. The middle box applies the rule to the usage in card 1; the Manager is not counted."}
<svg viewBox="0 0 640 144"><rect x="0" y="0" width="200" height="140" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="10" y="17" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">TODAY</text><text x="10" y="40" font-size="12" style="fill:var(--text-muted)">Manager</text><text x="190" y="40" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><text x="10" y="62" font-size="12" style="fill:var(--text-muted)">Team Lead</text><text x="190" y="62" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><text x="10" y="84" font-size="12" style="fill:var(--text-muted)">Tech Lead</text><text x="190" y="84" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><text x="10" y="106" font-size="12" style="fill:var(--text-muted)">dev-1</text><text x="190" y="106" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><text x="10" y="128" font-size="12" style="fill:var(--text-muted)">qa-w</text><text x="190" y="128" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><line x1="202" y1="70" x2="212" y2="70" style="stroke:var(--text-muted)" stroke-width="2"/><polygon points="218,70 210,65 210,75" style="fill:var(--text-muted)"/><rect x="220" y="0" width="200" height="140" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="230" y="17" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">PICKED BY FREE QUOTA</text><text x="230" y="40" font-size="12" style="fill:var(--text-muted)">Manager</text><text x="410" y="40" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3 (workspace)</text><rect x="224" y="48" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="62" font-size="12" style="fill:var(--c-success-text)">Team Lead</text><text x="410" y="62" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">c3</text><rect x="224" y="70" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="84" font-size="12" style="fill:var(--c-success-text)">Tech Lead</text><text x="410" y="84" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">c2</text><rect x="224" y="92" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="106" font-size="12" style="fill:var(--c-success-text)">dev-1</text><text x="410" y="106" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">c1</text><rect x="224" y="114" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="128" font-size="12" style="fill:var(--c-success-text)">qa-w</text><text x="410" y="128" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">c3</text><rect x="440" y="0" width="200" height="140" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5" stroke-dasharray="5 4"/><text x="450" y="17" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">FIXED PER ROLE</text><text x="450" y="40" font-size="12" style="fill:var(--text-muted)">Manager</text><text x="630" y="40" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><text x="450" y="62" font-size="12" style="fill:var(--text-muted)">Team Lead</text><text x="630" y="62" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><text x="450" y="84" font-size="12" style="fill:var(--text-muted)">Tech Lead</text><text x="630" y="84" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">c3</text><rect x="444" y="92" width="192" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="450" y="106" font-size="12" style="fill:var(--c-info-text)">dev-1</text><text x="630" y="106" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">c2</text><rect x="444" y="114" width="192" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="450" y="128" font-size="12" style="fill:var(--c-info-text)">qa-w</text><text x="630" y="128" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">c1</text></svg>
:::

**Question:** Does the spawn pick the account by that same rule, shared out over the agents already running?

:::option{title="Automatic, and you can name one" rec}
The score is divided by the agents already on that account, so five spawns do not all land on c3. `--account 2` overrides it. A respawn keeps its account unless that account is full.

**Risk:** c1 may have a bigger quota than c2 and c3, so equal percentages may not be equal work (not verified). **Undo:** remove the squad's list.
:::
:::option{title="A fixed account per role"}
Easy to predict, but one account can fill up while another is empty.
:::
:::option{title="One account per scope"}
Few messages cross accounts, but a single large scope still fills one account.
:::
:::

:::question{id="r1-q3" title="3 What happens when one account is full"}
**Category:** :chip[Process]{gray} :chip[Accounts]{teal}

**Context:** On 2026-12-11 you chose "the team waits": everyone holds, then all switch together. The reason was that agents on two accounts could not message each other. Since 0.13.5 they can.

:::svg{title="One account is full" caption="Illustrative."}
<svg viewBox="0 0 640 122"><rect x="0" y="0" width="200" height="118" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="10" y="17" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">C3 REACHES 90%</text><rect x="4" y="26" width="192" height="20" rx="4" style="fill:var(--c-warning-bg)"/><text x="10" y="40" font-size="12" style="fill:var(--c-warning-text)">Team Lead (c3)</text><text x="190" y="40" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-warning-text)">working</text><text x="10" y="62" font-size="12" style="fill:var(--text-muted)">qa-w (c3)</text><text x="190" y="62" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">idle</text><text x="10" y="84" font-size="12" style="fill:var(--text-muted)">Tech Lead (c2)</text><text x="190" y="84" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">working</text><text x="10" y="106" font-size="12" style="fill:var(--text-muted)">dev-1 (c1)</text><text x="190" y="106" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--text-base)">working</text><line x1="202" y1="60" x2="212" y2="60" style="stroke:var(--text-muted)" stroke-width="2"/><polygon points="218,60 210,55 210,65" style="fill:var(--text-muted)"/><rect x="220" y="0" width="200" height="118" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5"/><text x="230" y="17" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">ONLY C3 AGENTS MOVE</text><rect x="224" y="26" width="192" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="230" y="40" font-size="12" style="fill:var(--c-info-text)">Team Lead</text><text x="410" y="40" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">moves when free</text><rect x="224" y="48" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="62" font-size="12" style="fill:var(--c-success-text)">qa-w</text><text x="410" y="62" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">moves now</text><rect x="224" y="70" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="84" font-size="12" style="fill:var(--c-success-text)">Tech Lead</text><text x="410" y="84" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">keeps working</text><rect x="224" y="92" width="192" height="20" rx="4" style="fill:var(--c-success-bg)"/><text x="230" y="106" font-size="12" style="fill:var(--c-success-text)">dev-1</text><text x="410" y="106" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-success-text)">keeps working</text><rect x="440" y="0" width="200" height="118" rx="8" style="fill:var(--bg-surface);stroke:var(--border-color)" stroke-width="1.5" stroke-dasharray="5 4"/><text x="450" y="17" font-size="10" style="fill:var(--text-muted)" letter-spacing="0.5">THE TEAM MOVES</text><rect x="444" y="26" width="192" height="20" rx="4" style="fill:var(--c-info-bg)"/><text x="450" y="40" font-size="12" style="fill:var(--c-info-text)">Team Lead</text><text x="630" y="40" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-info-text)">finishes first</text><rect x="444" y="48" width="192" height="20" rx="4" style="fill:var(--c-danger-bg)"/><text x="450" y="62" font-size="12" style="fill:var(--c-danger-text)">qa-w</text><text x="630" y="62" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-danger-text)">waits</text><rect x="444" y="70" width="192" height="20" rx="4" style="fill:var(--c-danger-bg)"/><text x="450" y="84" font-size="12" style="fill:var(--c-danger-text)">Tech Lead</text><text x="630" y="84" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-danger-text)">waits</text><rect x="444" y="92" width="192" height="20" rx="4" style="fill:var(--c-danger-bg)"/><text x="450" y="106" font-size="12" style="fill:var(--c-danger-text)">dev-1</text><text x="630" y="106" font-size="12" font-weight="600" text-anchor="end" style="fill:var(--c-danger-text)">waits</text></svg>
:::

**Question:** In a squad with an account list, do only the agents on the full account move, while the others keep working?

:::option{title="Only the agents on the full account move" rec}
Each saves its notes and respawns on another allowed account. A squad without a list keeps "the team waits". This changes ADR 0043 for listed squads only.

**Risk:** more messages go through herdr. **Undo:** remove the squad's list.
:::
:::option{title="The whole team still moves together"}
Nothing new to build here, but it puts everyone back on one account and ends the split.
:::
:::

:::qa-copy
:::

## My defaults, veto by number

Nothing here is built yet. I build these unless you name one.

| # | Default | Why |
|---|---|---|
| D1 | Messages cross accounts through herdr, as in 0.13.5 | You rejected one shared session list on 2026-12-11 |
| D2 | A message to a blocked or starting agent waits in a file, and the watchdog sends it later (it runs every 60 s) | Today it is not delivered and the sender is only told so |
| D3 | The Manager stays on the workspace default | You talk to it there |
| D4 | The roster and the tab label show each agent's account | You can see who runs where |
| D5 | Pair scopes stay on one account | The pair's agents are subagents of one session |
| D6 | WSL first, Windows in a last ticket | Windows has its own launcher and auto-switch code |
| D7 | The account reaches a pane as `SQUAD_ACCOUNT`, which `cdefault` reads first | Your `.bashrc` line then works unchanged |
