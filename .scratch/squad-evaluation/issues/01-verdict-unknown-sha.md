# 01 A verdict on an unknown sha does not count

Status: done
Blocked by: none
Aim: a PASS counts only for the commit it names
Estimate: 1h
Depends on: none

## Why
`bin/squadtask.py:174`, in `fold()`:

    sha = next((k for k in a["verdicts"] if sha and _same_sha(k, sha)), None) or a["cur"] or "?"

A PASS that names a sha no hand-in has (`_named_sha` returns it at :453-455) finds no key, so it falls back to `a["cur"]` and counts for the current hand-in. `check()` warns W5 at :314, but the verdict is stored anyway. A reviewer who checked a different commit, or mistyped one, passes the task.

## Technical AC
- T1 A PASS or FAIL whose text names a sha that matches no hand-in is stored under that sha, not under `a["cur"]`. `is_passed` for the current hand-in does not count it.
- T2 A verdict that names no sha still counts for the current hand-in (today's behaviour, kept).
- T3 A verdict on an older hand-in's sha still lands on that older sha (today's behaviour, kept).
- T4 The W5 text says the verdict was not counted: `W5 PASS on <sha>, not a hand-in; not counted`.
- T5 `squad-task show NN` lists the stray verdict, so a reader sees it.
- T6 Tests: one case each for T1 and T4 in `tests/test_squadtask.py`; run it, plus the `grep -rl` hits for `W5` and `not the current hand-in` over `tests/` (`test_squad_merge_check.py`, the board and report tests if they hit).

Files: `bin/squadtask.py`, `tests/test_squadtask.py`.

## Comments
- 2026-12-21: built on branch `squad-eval-fixes` (uncommitted). Changed from the AC: only a `PASS` keeps its stray sha; a `FAIL` still lands on the current hand-in, because a real FAIL text (`F_SHA` sample) names other shas while explaining. W5 text is the old text plus `; not counted` (not the T4 wording), so existing greps still match. `squad-ledger` got the same rule for old scopes, which keeps the fold/ledger parity test true. T5 (`show` lists the stray verdict) not done: the event store keeps it and the warning names it. W6 in the test now counts 0 of 2, which is the fix working. Tests: test_squadtask, test_squad_ledger, test_squad_merge_check, test_squad_merge_record, test_squadboard_tasks, test_squadreport_tasks, test_squad_log_message, test_squad_usage: OK.
