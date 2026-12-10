"""Rule commands of `squad-process`: lint, rule, who, compose <role>.

  squad-process lint [--squad-dir D] [--plugin-root R] [--cards error|warn] [--hashes]
  squad-process compose <role> --home D [--agent A] [--out F] [--plugin-root R] [--squad-dir D] [--now ISO]
  squad-process rule <ID> [--squad-dir D] [--plugin-root R]
  squad-process who <ID> [--squad-dir D] [--plugin-root R]
  squad-process phase <merge|close|coach> --home D [--role R] [--plugin-root R] [--squad-dir D]
  squad-process team --home D [--has ROLE]
  squad-process skills <role> --home D --agent A --squad-dir S --plugin-root R --out DIR [--dry-run]
"""
import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import squadio  # noqa: E402
import squadcompose as sc  # noqa: E402
import squadrules as sr  # noqa: E402
import squadskills as sk  # noqa: E402

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def cmd_lint(a):
    root = a.plugin_root
    for home in a.home or ():
        try:
            sc.read_home(home)
        except sc.ComposeError as e:
            for line in e.lines:
                print(f"{home}: {line}")
            return 1
    errors, warnings, has_rules = sr.lint(root, a.squad_dir, a.cards)
    errors += sk.lint(root, a.squad_dir)  # here and not in sr.lint: squadskills imports squadrules
    if has_rules:
        pointer_errors, pointer_warnings = sk.lint_pointers(root, a.squad_dir)
        errors += pointer_errors
        warnings += pointer_warnings
    warnings += sk.alias_warnings(a.squad_dir)
    if not has_rules and not errors:
        print("no rule files")
        return 0
    for line in errors:
        print(line)
    for line in warnings:
        print(f"warning: {line}")
    if a.hashes and has_rules:
        rules, _tombs, _problems = sr.load_rules(sr.process_dir(root), root)
        for r in rules:
            print(f"{r.id} {r.hash}")
    return 1 if errors else 0


def _overlay(a):
    return os.path.join(a.squad_dir, sr.OVERLAY_FILE) if a.squad_dir else None


def _fail(e):
    for line in e.lines:
        print(line, file=sys.stderr)
    return 2


def cmd_compose(a):
    a.role = sr.canon(a.role)  # `token-coach` is the old name of `process-coach` (ADR 0041)
    try:
        if a.role not in sr.ROLES:
            raise sc.ComposeError(f"compose: unknown role {a.role!r} (one of {', '.join(sr.ROLES)})")
        info = sc.read_home(a.home)
        root, pin = a.plugin_root, info["pin"]
        if pin is None:
            root = root or sc.DEFAULT_ROOT
            print("squad-process: no `plugin:` pin in the home; composing from the running plugin", file=sys.stderr)
        else:
            if root is None:
                if pin[0] != sc.running_version():
                    raise sc.ComposeError(
                        f"compose: pin is plugin {pin[0]} but the running plugin is {sc.running_version()}; "
                        "pass --plugin-root <that version's plugin folder>")
                root = sc.DEFAULT_ROOT
        now = a.now or os.environ.get("SQUAD_COMPOSE_NOW") or \
            datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        text = sc.compose(a.role, a.home, root, _overlay(a), a.agent, now, pin)
    except sc.ComposeError as e:
        return _fail(e)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


def _runtime_root(a, info):
    """The plugin root compose uses for this home: the pinned runtime or the running plugin."""
    root, pin = a.plugin_root, info["pin"]
    if pin is not None and root is None and pin[0] != sc.running_version():
        raise sc.ComposeError(
            f"pin is plugin {pin[0]} but the running plugin is {sc.running_version()}; "
            "pass --plugin-root <that version's plugin folder>")
    return root or sc.DEFAULT_ROOT


def cmd_skills(a):
    """Copy the role's process skills into --out and print `<name>\t<plugin|squad>\t<listing bytes>` and a total.
    Exit 2 on a refusal, before anything is written."""
    a.role = sr.canon(a.role)
    try:
        if a.role not in sr.ROLES:
            raise sc.ComposeError(f"skills: unknown role {a.role!r} (one of {', '.join(sr.ROLES)})")
        info = sc.read_home(a.home)
        if info["team_source"] == "old":
            raise sc.old_format_error(a.home)
        pset = sk.plugin_dir(_runtime_root(a, info))
        squad = sk.squad_dir_of(a.squad_dir) if a.squad_dir else None
        ignored, got = None, []
        if not os.path.isdir(pset):  # a pin older than process skills: nothing, the squad folder included
            pin = info["pin"][0] if info["pin"] else "?"
            ignored = f"pin {pin} predates process skills; {squad}{os.sep} is ignored for this scope"
        else:
            squad_in = squad
            if squad and not os.path.isfile(os.path.join(a.squad_dir, sr.OVERLAY_FILE)):  # legacy squad
                squad_in = None
                ignored = f"legacy squad (no {sr.OVERLAY_FILE}); {squad}{os.sep} is ignored"
            got = [(s, meta) for s, meta in sk.effective_set(pset, squad_in)
                   if sk.targets(meta, a.role, info["facts"])]
        if ignored and squad and sk.skill_names(squad):
            print(f"squad-process: {ignored}", file=sys.stderr)
        total = 0
        for s, meta in got:
            if not a.dry_run:
                sk.copy(s.dir, os.path.join(a.out, s.name))
            size = sk.listing_bytes(s.name, meta)
            total += size
            print(f"{s.name}\t{s.source}\t{size}")
        print(f"total\t{len(got)}\t{total}")
    except sc.ComposeError as e:
        return _fail(e)
    return 0


def cmd_phase(a):
    """Print the rules of one phase (merge, close, coach) for a role (default manager) and the home's facts."""
    a.role = sr.canon(a.role)
    try:
        if a.phase not in sr.PHASES:
            raise sc.ComposeError(f"phase: unknown phase {a.phase!r} (one of {', '.join(sr.PHASES)})")
        if a.role not in sr.ROLES:
            raise sc.ComposeError(f"phase: unknown role {a.role!r} (one of {', '.join(sr.ROLES)})")
        info = sc.read_home(a.home)
        if info["team_source"] == "old":
            raise sc.old_format_error(a.home)
        rules, _n = sc.load_rules(_runtime_root(a, info), _overlay(a))
        got = sc.phase_rules(rules, a.role, info["facts"], a.phase)
    except sc.ComposeError as e:
        return _fail(e)
    print("\n".join(f"## {e.id} {e.title}\n{e.body}\n" for e in got), end="")
    return 0


def cmd_rule(a):
    try:
        print(sc.rule_text(sc.find_rule(a.plugin_root or sc.DEFAULT_ROOT, _overlay(a), a.id)), end="")
    except sc.ComposeError as e:
        return _fail(e)
    return 0


def cmd_team(a):
    """Print the home's team as a comma list of TEAM_KEYS tokens, `none` or `undecided`; with --has ROLE print nothing
    and exit 0 when the role is on the team (manager, dev, process-coach always are; an undecided team has only the
    Manager), 1 when not, 2 on an unknown role or an unreadable home. An old-format
    home exits 2 with the converter pointer."""
    a.has = sr.canon(a.has) if a.has is not None else None
    try:
        if a.has is not None and a.has not in sr.ROLES:
            raise sc.ComposeError(f"team: unknown role {a.has!r} (one of {', '.join(sr.ROLES)})")
        if not os.path.isdir(a.home):
            raise sc.ComposeError(f"team: --home {a.home!r} is not a directory")
        info = sc.read_home(a.home)
        if info["team_source"] == "old":
            raise sc.old_format_error(a.home)
    except sc.ComposeError as e:
        return _fail(e)
    team = info["team"]
    if a.has is None:
        print("undecided" if team is None else ", ".join(team) or "none")
        return 0
    if a.has == "manager":
        return 0
    if team is None:
        return 1
    return 0 if a.has in sr.IMPLICIT_ROLES or sr.ROLE_KEY.get(a.has, a.has) in team else 1


def cmd_who(a):
    try:
        e = sc.find_rule(a.plugin_root or sc.DEFAULT_ROOT, _overlay(a), a.id)
    except sc.ComposeError as ex:
        return _fail(ex)
    print("\n".join(sc.who_lines(e)))
    return 0


def main(argv=None):
    squadio.utf8_stdio()
    ap = argparse.ArgumentParser(prog="squad-process", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    lp = sub.add_parser("lint", help="check the rule files, the process skills and the squad's overlay",
                        description="check the rule files, the process skills and the squad's overlay; a when: key must be one of the team language (qa-white, qa-black, ba, tech-lead, design, architecture, a duty, goal, qa)")
    lp.add_argument("--squad-dir", default=os.environ.get("SQUAD_DIR"))
    lp.add_argument("--plugin-root", default=DEFAULT_ROOT)
    lp.add_argument("--home", action="append", help="also check this scope or goal home's team: line")
    lp.add_argument("--cards", choices=("error", "warn"), default="error")
    lp.add_argument("--hashes", action="store_true", help="after any problems print `<ID> <hash>` per rule")
    cp = sub.add_parser("compose", help="composed rules for one role")
    cp.add_argument("role")
    cp.add_argument("--home", required=True)
    cp.add_argument("--agent")
    cp.add_argument("--out")
    cp.add_argument("--now")
    pp = sub.add_parser("phase", help="print the rules that belong to one phase: merge, close or coach")
    pp.add_argument("phase")
    pp.add_argument("--home", required=True)
    pp.add_argument("--role", default="manager")
    tp = sub.add_parser("team", help="print the scope's team; --has ROLE exits 0/1")
    tp.add_argument("--home", required=True)
    tp.add_argument("--has", metavar="ROLE")
    kp = sub.add_parser("skills", help="copy a role's process skills into a folder and list them")
    kp.add_argument("role")
    kp.add_argument("--home", required=True)
    kp.add_argument("--agent", required=True)
    kp.add_argument("--out", required=True)
    kp.add_argument("--dry-run", action="store_true")
    for name, text in (("rule", "print the effective text of a rule"),
                       ("who", "which roles a rule acts on or only knows about, for each value of the duty and role "
                               "keys in its when: (ba, tech-lead, qa-white, qa-black, code-check, ...)")):
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("id")
    for p in (cp, pp, kp, sub.choices["rule"], sub.choices["who"]):
        p.add_argument("--squad-dir", default=os.environ.get("SQUAD_DIR"))
        p.add_argument("--plugin-root", default=None)
    a = ap.parse_args(argv)
    return {"lint": cmd_lint, "compose": cmd_compose, "phase": cmd_phase, "rule": cmd_rule, "who": cmd_who, "team": cmd_team,
            "skills": cmd_skills}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
