"""Process skills: frontmatter, skill hash, effective set, targeting, copy. stdlib only.

Contract: skills.md sections 2-6. A refusal is a squadcompose.ComposeError whose `lines` the CLI prints,
raised before anything is written.
"""
import hashlib
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import squadcompose as sc  # noqa: E402
import squadrules as sr  # noqa: E402

_slurp = sr.read_text  # utf-8-sig, CRLF to LF

PLUGIN_SKILLS = os.path.join("templates", "squad", "skills")
SQUAD_SKILLS = "skills"
LISTING_CAP = 1536  # characters: Claude Code's per-entry cut
DESCRIPTION_LIMIT = 300  # UTF-8 bytes of description + when_to_use (lint L3)
SQUAD_COPY_KEYS = ("squad-base", "squad-why", "squad-upstream")
SQUAD_KEYS = ("squad-roles", "squad-when") + SQUAD_COPY_KEYS
FIX = "run `squad-process upgrade --check`"
REFUSED = ("stale", "clash", "orphan")
_KEY = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):[ \t]*(.*)$")


def plugin_dir(plugin_root):
    return os.path.join(plugin_root, PLUGIN_SKILLS)


def squad_dir_of(squad_dir):
    return os.path.join(squad_dir, SQUAD_SKILLS)


def skill_names(folder):
    """The `sq-` entries of a skill set folder; README.md and other entries are skipped. A broken one (a file, a
    dangling link) is kept, so that it is refused and not skipped."""
    if not os.path.isdir(folder):
        return []
    return sorted(n for n in os.listdir(folder) if sr._SKILL.fullmatch(n))


def _split(skill_dir):
    """-> (frontmatter lines, body, the body's first line number) of SKILL.md. ValueError without a `---` block."""
    try:
        lines = _slurp(os.path.join(skill_dir, "SKILL.md")).split("\n")
    except FileNotFoundError:
        raise ValueError("no SKILL.md")
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"cannot read SKILL.md: {e}")
    end = next((i for i, ln in enumerate(lines[1:], 1) if ln.rstrip() == "---"), None)
    if lines[0].rstrip() != "---" or end is None:
        raise ValueError("SKILL.md has no `---` frontmatter block")
    return lines[1:end], "\n".join(lines[end + 1:]), end + 2


def _meta(header):
    out = {}
    for line in header:
        m = _KEY.match(line.rstrip())
        if m:
            value = m.group(2).strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            out[m.group(1)] = value
    return out


def frontmatter(skill_dir):
    """-> {key: value} of the flat `key: value` lines in the leading `---` block of SKILL.md. ValueError without one."""
    return _meta(_split(skill_dir)[0])


def _raise(error):
    raise error


def _files(skill_dir):
    """-> [(relative POSIX path, bytes)] of the files a copy takes, sorted. ValueError names one it cannot read."""
    out = []
    try:
        for dirpath, dirnames, filenames in os.walk(skill_dir, onerror=_raise, followlinks=True):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for name in filenames:
                path = os.path.join(dirpath, name)
                with open(path, "rb") as f:
                    out.append((os.path.relpath(path, skill_dir).replace(os.sep, "/"), f.read()))
    except OSError as e:
        raise ValueError(f"cannot read {e.filename}: {e.strerror}")
    return sorted(out)


def skill_hash(skill_dir):
    """First 8 hex digits of the sha256 over the folder: per file, sorted by POSIX path, `path\\n content \\n`."""
    h = hashlib.sha256()
    for rel, data in _files(skill_dir):
        try:
            data = sr.normalize(data.decode("utf-8")).encode("utf-8")
        except UnicodeDecodeError:
            pass
        h.update(rel.encode("utf-8", "surrogateescape") + b"\n" + data + b"\n")
    return h.hexdigest()[:8]


class Skill:
    """One name of the plugin set or the squad folder. `kind`: plugin, add, override, stale, clash or orphan."""

    def __init__(self, name, plugin, squad):
        self.name, self.plugin, self.squad = name, plugin, squad  # folders, None when that side lacks the name
        self.plugin_hash, self.base = None, None  # the squad copy's `squad-base`
        self.error = None  # why a file or the squad copy's frontmatter cannot be read
        if squad:
            try:
                self.base = frontmatter(squad).get("squad-base")
            except ValueError as e:
                self.error = f"bad frontmatter: {e}"
        try:
            _files(self.dir)
            if plugin and squad:
                self.plugin_hash = skill_hash(plugin)
        except ValueError as e:
            self.error = str(e)
        if not os.path.isdir(self.dir):
            self.error = "not a skill folder (a file or a dangling link)"
        if not squad:
            self.kind = "plugin"
        elif not plugin:
            self.kind = "add" if self.base is None else "orphan"
        elif self.base is None:
            self.kind = "clash"
        else:
            self.kind = "override" if self.base == self.plugin_hash else "stale"

    @property
    def dir(self):
        return self.squad or self.plugin

    @property
    def source(self):
        return "squad" if self.squad else "plugin"


def classify(plugin_skills, squad_skills=None):
    """-> {name: Skill} for every name in either folder; never refuses. `squad_skills` None: the plugin set only."""
    plugin = skill_names(plugin_skills)
    squad = skill_names(squad_skills) if squad_skills else []
    return {n: Skill(n, os.path.join(plugin_skills, n) if n in plugin else None,
                     os.path.join(squad_skills, n) if n in squad else None)
            for n in sorted(set(plugin) | set(squad))}


def _refusal(s):
    if s.kind == "stale":
        return (f"{s.name}: stale squad copy, squad-base {s.base} but the plugin skill is {s.plugin_hash}; {FIX}")
    if s.kind == "clash":
        return f"{s.name}: clash, the squad copy has no squad-base but the plugin has a skill of that name; {FIX}"
    return f"{s.name}: orphan, the squad copy has a squad-base but the plugin has no such skill; {FIX}"


def _checked(s):
    """-> frontmatter of the effective copy, targeting keys checked. ValueError with the reason."""
    meta = frontmatter(s.dir)
    _check_targeting(meta)
    return meta


def _check_targeting(meta):
    """ValueError on a missing or bad `squad-roles` or a bad `squad-when`."""
    if "squad-roles" not in meta:
        raise ValueError("no squad-roles")
    roles = meta["squad-roles"]
    if roles not in ("all", "none"):
        unknown = [r for r in (p.strip() for p in roles.split(",")) if sr.canon(r) not in sr.ROLES]
        if unknown:
            raise ValueError(f"unknown role {unknown[0]!r} in squad-roles")
    try:
        sr.check_when_combination(meta.get("squad-when"))
    except ValueError as e:
        raise ValueError(f"cannot read squad-when: {e}")


def effective_set(plugin_skills, squad_skills=None):
    """-> [(Skill, frontmatter)] by name. ComposeError on a stale, clash, orphan, bad frontmatter or unreadable skill."""
    out, problems = [], []
    for s in classify(plugin_skills, squad_skills).values():
        if s.error:  # unreadable, whatever the plugin has
            problems.append(f"{s.name}: {s.error}")
        elif s.kind in REFUSED:
            problems.append(_refusal(s))
        else:
            try:
                out.append((s, _checked(s)))
            except ValueError as e:
                problems.append(f"{s.name}: bad frontmatter: {e}")
    if problems:
        raise sc.ComposeError(*problems)
    return out


def _one_line_problems(header, meta):
    """L3: `description` and `when_to_use` are one non-empty line each, and short enough together."""
    out, seen = [], {}
    for i, line in enumerate(header):
        m = _KEY.match(line.rstrip())
        if m and m.group(1) in ("description", "when_to_use"):
            after = next((ln for ln in header[i + 1:] if ln.strip()), "")
            seen[m.group(1)] = m.group(2).startswith(("|", ">")) or after.startswith((" ", "\t"))
    if "description" not in seen:
        out.append("no description")
    for key, multi in seen.items():
        if multi:
            out.append(f"{key} must be one line (no `|` or `>` block, no indented line)")
        elif not meta[key].strip():
            out.append(f"{key} is empty")
    size = sum(len(meta[key].encode("utf-8")) for key in seen)
    if not out and size > DESCRIPTION_LIMIT:
        out.append(f"description and when_to_use are {size} bytes, over {DESCRIPTION_LIMIT}")
    return out


def _lint_skill(skill_dir, name, where, squad_copy):
    """L1, L3-L6 and the writing checks of one skill folder -> error lines starting with `where`."""
    try:
        header, body, body_line = _split(skill_dir)
    except ValueError as e:
        return [f"{where}: {e}"]
    meta, out = _meta(header), []
    if meta.get("name", name) != name:
        out.append(f"name {meta['name']!r} does not match the folder")
    out += _one_line_problems(header, meta)
    if meta.get("disable-model-invocation", "").split("#")[0].strip().strip("\"'").lower() == "true":
        out.append("disable-model-invocation: true is not allowed, a role must be able to invoke the skill")
    try:
        _check_targeting(meta)
    except ValueError as e:
        out.append(str(e))
    out += [f"unknown key {key}" for key in meta if key.startswith("squad-") and key not in SQUAD_KEYS]
    if not squad_copy:
        out += [f"{key} belongs in a squad copy, not a plugin skill" for key in SQUAD_COPY_KEYS if key in meta]
    else:
        if not meta.get("squad-why", "").strip():
            out.append("no squad-why")
        if meta.get("squad-upstream") not in sr.UPSTREAM:
            out.append(f"squad-upstream must be {' | '.join(sr.UPSTREAM)}, got {meta.get('squad-upstream', '')!r}")
    out = [f"{where}: {line}" for line in out]
    sr._writing(body, body_line, f"{where}/SKILL.md", out)
    return out


def _lean_skills(squad_dir):
    """-> (the `skills` names of <squad>/settings/lean.json, both of all roles and of `manager`, error lines)."""
    try:
        with open(os.path.join(squad_dir, "settings", "lean.json"), encoding="utf-8-sig") as f:
            data = json.load(f)
    except FileNotFoundError:
        return [], []
    except (OSError, ValueError) as e:
        return [], [f"settings/lean.json: cannot read: {e}"]
    blocks = [data, data.get("manager")] if isinstance(data, dict) else []
    lists = [b.get("skills") for b in blocks if isinstance(b, dict)]
    return [n for names in lists if isinstance(names, list) for n in names if isinstance(n, str)], []


def lint(plugin_root, squad_dir=None):
    """-> error lines for the plugin skill set and, with `squad_dir`, <squad>/skills/ (contract section 8:
    L1-L7 and L10). Every copy is checked, an overridden one too."""
    pset, squad = plugin_dir(plugin_root), squad_dir_of(squad_dir) if squad_dir else None
    out = []
    for folder, label in ((pset, PLUGIN_SKILLS.replace(os.sep, "/")), (squad, SQUAD_SKILLS)):
        if not folder or not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if name.startswith(".") or name in ("README.md", "__pycache__"):
                continue
            path, where = os.path.join(folder, name), f"{label}/{name}"
            if not os.path.isdir(path):
                if folder == squad or sr._SKILL.fullmatch(name):
                    out.append(f"{where}: not a skill folder (a file or a dangling link)")
            elif not sr._SKILL.fullmatch(name):
                out.append(f"{where}: folder name does not match sq-<name> (lower case, digits, single dashes)")
            else:
                out += _lint_skill(path, name, where, folder == squad)

    skills = classify(pset, squad)
    taken = {}  # name -> where else it is used (L7)
    commands = os.path.join(plugin_root, "skills")
    if os.path.isdir(commands):
        taken = {n: "the plugin skills/ folder" for n in os.listdir(commands)
                 if os.path.isdir(os.path.join(commands, n))}
    if squad_dir:
        lean, errors = _lean_skills(squad_dir)
        out += errors
        taken.update((n, "lean.json skills") for n in lean)
    for name, s in skills.items():
        if name in taken:
            out.append(f"{name}: duplicate name, also in {taken[name]}")
        if s.error:  # a broken entry or SKILL.md has its line already; this is for another unreadable file
            if not any(f"/{name}: " in line for line in out):
                out.append(f"{name}: {s.error}")
        elif s.kind in REFUSED:
            out.append(_refusal(s))
    return out


def _allowed(when):
    """-> {key: the values a valid `when:` allows}; a repeated key is intersected."""
    out = {}
    for key, values in sr._conditions(when) if when and when.strip() else ():
        out[key] = out.get(key, set(values)) & set(values)
    return out


def _narrower(skill_when, rule_when):
    """True when some facts attach the rule but do not deliver the skill, judged key by key."""
    rule = _allowed(rule_when)
    return any(not rule.get(key, set(sr.WHEN_KEYS[key])) <= values for key, values in _allowed(skill_when).items())


def alias_warnings(squad_dir):
    """Squad skills whose `squad-roles` names `process-coach`: older pins refuse every spawn on it (ADR 0041)."""
    folder = squad_dir_of(squad_dir) if squad_dir else None
    out = []
    for name in skill_names(folder) if folder and os.path.isdir(folder) else []:
        try:
            roles = frontmatter(os.path.join(folder, name)).get("squad-roles", "")
        except (OSError, ValueError):
            continue
        if "process-coach" in [r.strip() for r in roles.split(",")]:
            out.append(f"{SQUAD_SKILLS}/{name}: squad-roles names process-coach; write token-coach through 0.12.x "
                       f"(older pins refuse every spawn on it)")
    return out


def lint_pointers(plugin_root, squad_dir=None):
    """-> (errors, warnings) of the `skill:` lines of the effective rules (contract section 8, L9). A broken skill or
    overlay has its error from lint already and is not reported again."""
    overlay = os.path.join(squad_dir, sr.OVERLAY_FILE) if squad_dir else None
    try:
        rules, _ops = sc.effective_rules(plugin_root, overlay)
    except sc.ComposeError as e:
        return [], [f"rule skill: lines not checked: {line}" for line in e.lines]
    legacy = not (overlay and os.path.isfile(overlay))  # a legacy squad gets the plugin set only
    skills = classify(plugin_dir(plugin_root), None if legacy else squad_dir_of(squad_dir))
    metas = {}
    for name, s in skills.items():
        if not s.error and s.kind not in REFUSED:
            try:
                metas[name] = _checked(s)
            except ValueError:
                pass
    errors, warnings, pointed = [], [], set()
    for rule in rules:
        name = rule.skill
        if not name:
            continue
        pointed.add(name)
        where = f"{rule.id}: skill: {name}"
        if f"`{name}`" not in rule.body:
            errors.append(f"{where}: the body does not name `{name}`")
        if name not in skills:
            errors.append(f"{where}: no such skill")
        if name not in metas:
            continue
        meta = metas[name]
        reach = meta["squad-roles"]
        reached = sr.ROLES if reach == "all" else sr._roles(reach)
        wanted = rule.roles + rule.aware
        missed = [r for r in (sr.ROLES if "all" in wanted else dict.fromkeys(wanted)) if r not in reached]
        if missed:
            errors.append(f"{where}: the skill does not reach {', '.join(missed)} (squad-roles: {reach})")
        try:
            if _narrower(meta.get("squad-when"), rule.when):
                warnings.append(f"{where}: squad-when `{meta['squad-when']}` is narrower than the rule's "
                                f"when: `{rule.when or 'always'}`")
        except ValueError:
            pass  # a bad `when:` on the rule has its error from lint already
    warnings += [f"{name}: no rule points at this skill" for name in metas if name not in pointed and metas[name]["squad-roles"] != "none"]
    return errors, warnings


def targets(meta, role, facts):
    roles = meta["squad-roles"]
    if roles != "all" and sr.canon(role) not in sr._roles(roles):  # `none` is not a role name
        return False
    return sr.matches(meta.get("squad-when"), facts)


def listing_bytes(name, meta):
    """UTF-8 bytes of name + description + when_to_use, cut at LISTING_CAP characters."""
    return len((name + meta.get("description", "") + meta.get("when_to_use", ""))[:LISTING_CAP].encode("utf-8"))


def copy(skill_dir, dest):
    """A plain copy with symlinks resolved; `dest` is replaced."""
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.copytree(skill_dir, dest, ignore=shutil.ignore_patterns("__pycache__"))
