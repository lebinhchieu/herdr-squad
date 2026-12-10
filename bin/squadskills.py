"""Process skills: frontmatter, skill hash, effective set, targeting, copy. stdlib only.

Contract: skills.md sections 2-6. A refusal is a squadcompose.ComposeError whose `lines` the CLI prints,
raised before anything is written.
"""
import hashlib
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
FIX = "run `squad-process upgrade --check`"
REFUSED = ("stale", "clash", "orphan")
_NAME = re.compile(r"^sq-[a-z0-9]+(-[a-z0-9]+)*$")
_KEY = re.compile(r"^([A-Za-z][A-Za-z0-9_-]*):[ \t]*(.*)$")


def plugin_dir(plugin_root):
    return os.path.join(plugin_root, PLUGIN_SKILLS)


def squad_dir_of(squad_dir):
    return os.path.join(squad_dir, SQUAD_SKILLS)


def skill_names(folder):
    """The skill folders of a skill set folder; README.md and other entries are skipped."""
    if not os.path.isdir(folder):
        return []
    return sorted(n for n in os.listdir(folder) if _NAME.match(n) and os.path.isdir(os.path.join(folder, n)))


def frontmatter(skill_dir):
    """-> {key: value} of the flat `key: value` lines in the leading `---` block of SKILL.md. ValueError without one."""
    try:
        lines = _slurp(os.path.join(skill_dir, "SKILL.md")).split("\n")
    except FileNotFoundError:
        raise ValueError("no SKILL.md")
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"cannot read SKILL.md: {e}")
    end = next((i for i, ln in enumerate(lines[1:], 1) if ln.rstrip() == "---"), None)
    if lines[0].rstrip() != "---" or end is None:
        raise ValueError("SKILL.md has no `---` frontmatter block")
    out = {}
    for line in lines[1:end]:
        m = _KEY.match(line.rstrip())
        if m:
            value = m.group(2).strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            out[m.group(1)] = value
    return out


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
    if "squad-roles" not in meta:
        raise ValueError("no squad-roles")
    roles = meta["squad-roles"]
    if roles not in ("all", "none"):
        unknown = [r for r in (p.strip() for p in roles.split(",")) if r not in sr.ROLES]
        if unknown:
            raise ValueError(f"unknown role {unknown[0]!r} in squad-roles")
    try:
        sr.check_when_combination(meta.get("squad-when"))
    except ValueError as e:
        raise ValueError(f"cannot read squad-when: {e}")
    return meta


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


def targets(meta, role, facts):
    roles = meta["squad-roles"]
    if roles != "all" and role not in [r.strip() for r in roles.split(",")]:  # `none` is not a role name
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
