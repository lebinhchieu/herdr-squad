# 0054: lean.json has a Manager set and can keep a claude.ai connector

Status: accepted (Chieu, 2027-01-01). Relates to 0038 (process skills reach a role through `--add-dir`); its text does not change.

Seen in: product squads outside this repo. Their Manager needs the Microsoft 365 connector, and `settings/lean.json` could neither keep a connector nor give the Manager a set of its own.

## Context
- `--strict-mcp-config` shuts out every claude.ai connector. A connector cannot be declared in `--mcp-config` (measured, claude 2.1.358: `claudeai-proxy` fails, a plain http entry needs its own sign-in).
- `allowedMcpServers` in the `--settings` file, matched by `serverUrl`, without the strict flag, loads the listed connector and no other (measured headless and interactive).
- `serverName` there takes no spaces, so a connector can only be matched by address. Only `claude mcp list` prints it.

## Decision
- The top level of `lean.json` is for every role. `manager` replaces its keys for the Manager only. Not `manager` and `others` blocks: older pinned runtimes read the top level only and would give the other roles nothing.
- `connectors` names connectors as claude.ai shows them. A role with one starts without `--strict-mcp-config`, and its settings get `allowedMcpServers` = the connectors' addresses and the listed `mcp` servers (by address, or by command line for stdio). A role with none starts as before.
- Addresses come from `claude mcp list` at each spawn. A missing or signed-out connector warns. Its address is still allowed when an earlier lookup saw it (`~/.cache/squad/connectors.json`): during an account switch the new pane can be on another account than the spawner.
- Generated files form two groups per home, `roles/_lean/manager` and `roles/_lean/others`: the copied skills, `CLAUDE.md` and the server list. Process skills, rules and settings stay per agent, because they differ per role.

## Alternatives rejected
`deniedMcpServers` with every other connector: a connector added later would load. Content-named group folders, never rewritten: more than the two groups asked for, and old ones pile up.

## Known limits
- Weaker than the strict flag: an `allowedMcpServers` in the project's settings files adds to the list, and a managed policy can override it.
- A group folder is shared: after `lean.json` or the account's skills change, agents already running see the new copies, and a removed skill is gone for them too. Only a changed file is written.
- A pinned scope gets this when its pin moves to a release that has it.
