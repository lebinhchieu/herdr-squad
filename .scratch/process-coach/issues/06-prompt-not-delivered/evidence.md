## Behaviour
- AC1 not reproduced: the pilot form on 01's sha (`git archive 86a2679`) with `--squad probe` exited 1 with no output, three times (herdr here has no probe squad/workspace), so no herdr output of a trust dialog could be quoted. From the code: with the agent `blocked` the old script typed the prompt (`herdr agent prompt`) into the dialog and left `started` null, no marker. Whether typed text can pick a trust option is unverified: needs a person at a fresh path.
- AC2 `test_a_failed_start_with_the_agent_found_still_sends_the_prompt_once`: start fails `agent_not_ready`, agent found: one `agent prompt`, session in JSON.
- AC3 `test_a_blocked_agent_gets_nothing_typed_and_a_marker`: no `agent prompt`, no `send-keys`, `started` false, warning, marker `<spawner>/<prompt line>/notyped`; watchdog `test_a_notyped_marker_names_read_and_prompt_never_send_keys`: message has `herdr agent read` and `herdr agent prompt`, no `send-keys`.
- AC4 `test_a_failed_start_with_no_agent_exits_1_and_says_no_prompt_was_sent`.
- AC5: test_squad_spawn 139, test_squad_watchdog 124, test_squad_respawn 35, test_windows_safe 14, test_utf8_helpers 14, test_instructions 16: OK.

## Changelog lines
- squad-spawn: a failed `agent start` with the agent found goes on (prompt sent); no agent: exit 1, "first prompt was not sent".
- squad-spawn: an agent blocked on a dialog gets no typed prompt and no Enter; `started` false, warning, marker with `notyped`. squad-watchdog tells the spawner to `herdr agent read` / `herdr agent prompt`, never `send-keys`.
