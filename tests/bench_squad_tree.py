"""Bench for `squad-tree` (read-only; test-only helper of .scratch/squads-pane/measure.md). Not a test: run_suite skips it.

  python3 tests/bench_squad_tree.py REPO time    one run: wall, user, sys, JSON bytes (subprocess, like the pane)
  python3 tests/bench_squad_tree.py REPO cold    evict REPO/.claude/squads, REPO/.git and bin/ from the page cache, then `time`
  python3 tests/bench_squad_tree.py REPO count   in-process build: git / herdr subprocess calls and the time they take
  python3 tests/bench_squad_tree.py REPO prof    in-process build under cProfile, top 14 by cumulative time
"""
import cProfile, io, json, os, pstats, resource, subprocess, sys, time
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin"
repo, mode = sys.argv[1], sys.argv[2]
if mode == "cold":  # posix_fadvise(DONTNEED) drops clean pages without root (drop_caches needs root)
    for top in (repo + "/.claude/squads", repo + "/.git", str(BIN)):
        for d, _, fs in os.walk(top):
            for f in fs:
                try:
                    fd = os.open(os.path.join(d, f), os.O_RDONLY)
                    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                    os.close(fd)
                except OSError:
                    pass
if mode in ("time", "cold"):
    t, r0 = time.perf_counter(), resource.getrusage(resource.RUSAGE_CHILDREN)
    p = subprocess.run(["python3", str(BIN / "squad-tree"), "--json", "--repo", repo], capture_output=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    print(json.dumps({"wall": round(time.perf_counter() - t, 3), "user": round(r1.ru_utime - r0.ru_utime, 3),
                      "sys": round(r1.ru_stime - r0.ru_stime, 3), "bytes": len(p.stdout), "rc": p.returncode}))
    sys.exit()
sys.dont_write_bytecode = True
sys.path.insert(0, str(BIN))
import squadtree  # noqa: E402

calls, run = {"git": [0, 0.0], "herdr": [0, 0.0]}, subprocess.run


def counting(argv, *a, **k):
    t = time.perf_counter()
    try:
        return run(argv, *a, **k)
    finally:
        if argv[0] in calls:
            calls[argv[0]][0] += 1
            calls[argv[0]][1] = round(calls[argv[0]][1] + time.perf_counter() - t, 3)


subprocess.run = counting
pr = cProfile.Profile()
t = time.perf_counter()
if mode == "prof":
    pr.enable()
squadtree.build({"repo": Path(repo), "names": []})
pr.disable()
if mode == "prof":
    out = io.StringIO()
    pstats.Stats(pr, stream=out).strip_dirs().sort_stats("cumulative").print_stats(14)
    print(out.getvalue())
else:
    print(json.dumps({"build_s": round(time.perf_counter() - t, 3), **calls}))
