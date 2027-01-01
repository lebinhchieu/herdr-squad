// Everything of the po-inbox mod that touches `$`. The only file access is `$.fs.stat`; the only
// process is the plugin's own bin/squad-inbox, run by argv (no shell). PI-04's pane calls answerItem.
import { atom, read, update } from 'claude-code'

import type { InboxItem, InboxSnapshot, InboxUi } from '../../types'
import { describePrompt, listGroups, newOpenIds, parseSnapshot, sanitize, toastText, waitingItems } from './core'

export const inboxAtom = atom({ plugin: 'squad', key: 'inbox' } as const, null)
export const errorAtom = atom({ plugin: 'squad', key: 'inboxError' } as const, null)
const FRESH_UI: InboxUi = { isOpen: false, screen: 'list', id: null, detail: false, picked: {}, draft: {}, pending: null, notice: null, rev: 0, more: [] }
export const uiAtom = atom({ plugin: 'squad', key: 'ui' } as const, FRESH_UI)

const POLL_MS = 2000
const CLI_TIMEOUT_MS = 20000
const WATCHED = ['inbox.jsonl', 'escalations.md']

// Module state: one load of the mod, one session. A reload starts it over (the atoms stay).
const run = {
  home: '',
  homeArgs: [] as string[], // `--home <home>` in a session resumed by hand: the CLI finds no SCOPE_DIR / GOAL_DIR there
  cwd: '', // of session.start: where squad-whoami looks for rosters
  staleName: '', // the rostered name of a session the roster does not hold (yet)
  isPending: false,
  sig: '',
  timer: undefined as { cancel: () => void } | undefined,
  isCommandRegistered: false,
  inflight: new Set<string>(),
  failed: new Set<string>(),
  busy: false,
  sent: new Set<string>(),
  tries: new Map<string, number>(),
}

// T2: a Manager (SQUAD_ROLE=manager) with a home. Anything else loads the mod and does nothing.
// No SQUAD_ROLE: `claude --resume` typed by hand sets none, so the roster row of the session id decides, as in the hooks.
export async function homeOf($: any, cwd: string): Promise<string | null> {
  run.cwd = cwd
  run.homeArgs = []
  const role = await $.env.get('SQUAD_ROLE')
  if (!role) return rosterHome($)
  if (role !== 'manager') return null
  const scope = await $.env.get('SCOPE_DIR')
  if (scope) return scope
  const goal = await $.env.get('GOAL_DIR')
  return goal ? goal : null
}

async function rosterHome($: any): Promise<string | null> {
  const found: Record<string, string> = {}
  try {
    const stdin = JSON.stringify({ session_id: String(await $.session.id()), cwd: run.cwd })
    const r = await $.process.run(['python3', `${$.plugin.root}/bin/squad-whoami`, '--stale'], { stdin, timeoutMs: CLI_TIMEOUT_MS })
    for (const l of r.stdout.split(/\r?\n/)) {
      const at = l.indexOf('=')
      if (at > 0) found[l.slice(0, at)] = l.slice(at + 1)
    }
  } catch {
    return null // a plain session must not notice this lookup
  }
  const name = found.STALE_NAME ?? ''
  if (name && name !== run.staleName) {
    await $.ui.toast(`This session is ${name}, but the squad's roster holds another session: no /inbox and no guards here. Fix: squad-respawn ${name}`)
  }
  run.staleName = name
  const home = found.SQUAD_ROLE === 'manager' ? found.SCOPE_DIR || found.GOAL_DIR : ''
  if (!home) return null
  run.homeArgs = ['--home', home]
  return home
}

// The watchdog corrects a stale roster within a minute: ask again after a turn, only in a session that got the notice.
export async function startIfKnownNow($: any): Promise<void> {
  if (run.home || !run.staleName) return
  const home = await homeOf($, run.cwd)
  if (home) await start($, home)
}

export function isActive(): boolean {
  return run.home !== ''
}

function failure(r: { exitCode: number; stdout: string; stderr: string }): string {
  const said = sanitize((r.stderr || r.stdout).trim()).split('\n')[0].slice(0, 300)
  return said || `squad-inbox exited ${r.exitCode}`
}

// `bin/squad-inbox` has no extension, so Windows cannot spawn it by argv; python3 runs it.
export function cliArgv(root: string, ...args: string[]): string[] {
  return ['python3', `${root}/bin/squad-inbox`, ...run.homeArgs, ...args]
}

async function setError($: any, message: string | null): Promise<void> {
  await update($, errorAtom, () => message)
}

// Runs `list --json`. A crash, a non-zero exit or a snapshot that fails the contract keeps the last
// good snapshot and sets the error state; it never throws.
export async function refresh($: any): Promise<boolean> {
  try {
    const r = await $.process.run(cliArgv($.plugin.root, 'list', '--json'), { timeoutMs: CLI_TIMEOUT_MS })
    if (r.exitCode !== 0) throw new Error(`squad-inbox list failed: ${failure(r)}`)
    const parsed = parseSnapshot(r.stdout)
    if (!parsed.ok) throw new Error(parsed.error)
    const prev = await read($, inboxAtom)
    await update($, inboxAtom, () => parsed.snapshot)
    await setError($, null)
    const fresh = newOpenIds(prev, parsed.snapshot)
    const added = parsed.snapshot.items.filter((i) => fresh.includes(i.id))
    if (added.length === 1) await $.ui.toast(toastText(added[0]))
    else if (added.length > 1) await $.ui.toast(`${added.length} new items in the inbox`)
    return true
  } catch (e) {
    try {
      await setError($, e instanceof Error ? e.message : String(e))
    } catch {
      // the error state is best effort; a hook must not throw
    }
    return false
  }
}

async function signature($: any): Promise<string> {
  const parts: string[] = []
  for (const name of WATCHED) {
    try {
      const st = await $.fs.stat(`${run.home}/${name}`)
      parts.push(`${st.mtimeMs}:${st.size}`)
    } catch {
      parts.push('none')
    }
  }
  return parts.join('|')
}

// One poll tick: two stats, and the CLI only when one changed. No second run while one is pending.
export async function tick($: any): Promise<void> {
  if (run.isPending) return
  run.isPending = true
  try {
    const sig = await signature($)
    if (sig === run.sig) return
    if (await refresh($)) run.sig = sig
  } finally {
    run.isPending = false
  }
}

async function sendAndMark($: any, id: string, text: string): Promise<void> {
  try {
    if (!run.sent.has(id)) {
      const sent = await $.prompt.submit({ text })
      if (sent && sent.drop !== undefined) throw new Error(`the prompt was not accepted: ${sent.drop}`)
      run.sent.add(id)
    }
    const r = await $.process.run(
      cliArgv($.plugin.root, 'delivered', id, '--session', String(await $.session.id())),
      { timeoutMs: CLI_TIMEOUT_MS },
    )
    if (r.exitCode !== 0) throw new Error(`squad-inbox delivered failed: ${failure(r)}`)
    run.failed.delete(id)
    run.sent.delete(id)
    run.tries.delete(id)
    await refresh($)
  } catch (e) {
    // No `delivered`: retried once at the next turn.complete (the answer is never submitted twice),
    // then dropped with the error left showing.
    run.failed.add(id)
    try {
      await patchUi($, { notice: { tone: 'error', text: `${id} saved. Waiting for the Manager; it will be sent again when the Manager's turn ends.` } })
      await setError($, e instanceof Error ? e.message : String(e))
    } catch {
      // best effort
    }
  } finally {
    run.inflight.delete(id)
  }
}

// $.prompt.submit waits for the running turn (spike S1) and awaiting it inside a hook never ran
// (spike S1b): start it unawaited. One submit per item at a time.
export function deliver($: any, item: { id: string; title: string }, answerText: string): void {
  if (run.inflight.has(item.id)) return
  const tries = run.tries.get(item.id) ?? 0
  if (tries >= 2) return
  run.tries.set(item.id, tries + 1)
  run.inflight.add(item.id)
  void sendAndMark($, item.id, describePrompt(item, answerText))
}

export async function deliverWaiting($: any): Promise<void> {
  const snap = await read($, inboxAtom)
  if (!snap) return
  for (const it of waitingItems(snap)) {
    if (it.answer) deliver($, it, it.answer.text)
  }
}

export async function retryFailed($: any): Promise<void> {
  if (run.failed.size === 0) return
  const snap = await read($, inboxAtom)
  if (!snap) return
  const again = waitingItems(snap).filter((it) => run.failed.has(it.id))
  for (const it of again) {
    if (it.answer) deliver($, it, it.answer.text)
  }
}

export type AnswerInput = { id: string; option?: string; text?: string; note?: string }
export type AnswerResult = { ok: true; message?: string } | { ok: false; message: string; exit?: number }

// The pane's submit (PI-04): record the answer through the CLI (text by stdin), then hand it to the model.
export async function answerItem($: any, input: AnswerInput): Promise<AnswerResult> {
  const sent = input.text ?? input.note ?? ''
  const argv = cliArgv($.plugin.root, 'answer', input.id)
  if (input.option) argv.push('--option', input.option)
  argv.push('--source', 'pane')
  let r
  try {
    r = await $.process.run(argv, { stdin: sent, timeoutMs: CLI_TIMEOUT_MS })
  } catch (e) {
    return { ok: false, message: e instanceof Error ? e.message : String(e) }
  }
  if (r.exitCode !== 0) {
    await refresh($)
    return { ok: false, message: failure(r), exit: r.exitCode }
  }
  await refresh($)
  const snap = await read($, inboxAtom)
  const item: InboxItem | undefined = snap?.items.find((it) => it.id === input.id)
  if (!item?.answer) {
    // Recorded but not readable back: send nothing; the item stays answered-waiting and the redelivery sends the recorded text.
    return { ok: true, message: `${input.id} answered; it is delivered to the Manager at the next start` }
  }
  deliver($, { id: input.id, title: item.title }, item.answer.text)
  return { ok: true }
}

// session.start: register once, load, redeliver, and leave exactly one timer however often it fires.
export async function start($: any, home: string): Promise<void> {
  run.home = home
  run.busy = false
  await update($, uiAtom, () => FRESH_UI)
  if (!run.isCommandRegistered) {
    run.isCommandRegistered = true
    await $.command.register({ name: 'inbox', description: 'Open the PO inbox: items to answer or read' })
  }
  if (run.timer) run.timer.cancel()
  run.timer = undefined
  const sig = await signature($)
  run.sig = (await refresh($)) ? sig : ''
  await deliverWaiting($)
  run.timer = $.clock.every(POLL_MS, () => {
    void tick($)
  })
}

export function stop(): void {
  if (run.timer) run.timer.cancel()
  run.timer = undefined
  run.home = ''
  run.homeArgs = []
  run.staleName = ''
  run.sent.clear()
  run.tries.clear()
}

export async function openPane($: any): Promise<void> {
  await update($, uiAtom, (ui) => ({ ...ui, isOpen: true, screen: 'list', id: null, detail: false, notice: null }))
  // Opening an open pane would only retitle it and leave the keys in the prompt: close it first so focus is asked afresh.
  await $.ui.close({ id: 'inbox' })
  await $.ui.open({ id: 'inbox', title: 'Inbox', focus: true, rows: 18 })
}

// What the band and the pane draw from; the state scan only follows atoms read in their own file.
export async function readView($: any): Promise<{ ui: InboxUi; snap: InboxSnapshot | null; error: string | null }> {
  return { ui: await read($, uiAtom), snap: await read($, inboxAtom), error: await read($, errorAtom) }
}

// --- the pane's handlers (PI-04) ---------------------------------------------------------------
// Each is a top-level function so a closure in ui.tsx may hand it `$`.

export async function patchUi($: any, patch: Partial<InboxUi>): Promise<void> {
  await update($, uiAtom, (ui) => ({ ...ui, ...patch }))
}

export async function goTo($: any, screen: InboxUi['screen'], id: string | null): Promise<void> {
  await update($, uiAtom, (ui) => ({ ...ui, screen, id, detail: false, notice: null, more: [] }))
  if (screen === 'list' || screen === 'done') await focusTop($, screen)
}

// The host keeps the scroll the old page had (it only scrolls as far as the focused button needs), so a list opened
// from a scrolled item would start scrolled down and hide its heading row. Focus the first button of the page: the
// Done button of the list (else its first item), the Back button of the Done list.
export async function focusTop($: any, screen: 'list' | 'done'): Promise<void> {
  let key = 'back'
  if (screen === 'list') {
    const snap = await read($, inboxAtom)
    const g = snap ? listGroups(snap) : null
    const first = g ? [...g.blocks, ...g.nothing, ...g.waiting][0] : undefined
    key = snap && snap.items.some((it) => it.state === 'done') ? 'done' : first ? first.id : ''
  }
  if (key === '') return
  try {
    await $.ui.focus({ requestId: 'inbox', key })
  } catch {
    // the host may refuse (the pane lost the keys); the page is still right
  }
}

export async function pickOption($: any, id: string, value: string): Promise<void> {
  await update($, uiAtom, (ui) => ({ ...ui, picked: { ...ui.picked, [id]: value } }))
}

export async function setDraft($: any, id: string, text: string): Promise<void> {
  await update($, uiAtom, (ui) => ({ ...ui, draft: { ...ui.draft, [id]: text } }))
}

function without<T>(m: Record<string, T>, id: string): Record<string, T> {
  const out: Record<string, T> = {}
  for (const k of Object.keys(m)) if (k !== id) out[k] = m[k]
  return out
}

// B-09/B-10: `read R<n>` once; a second press while it runs does nothing.
export async function markRead($: any, id: string): Promise<void> {
  if (run.busy) return
  run.busy = true
  await patchUi($, { pending: id })
  let notice: InboxUi['notice']
  let next: Partial<InboxUi> = {}
  let focus = false
  try {
    const r = await $.process.run(cliArgv($.plugin.root, 'read', id), { timeoutMs: CLI_TIMEOUT_MS })
    await refresh($)
    if (r.exitCode === 0) {
      notice = { tone: 'ok', text: `${id} marked read.` }
      next = { screen: 'list', id: null }
      focus = true
    } else {
      notice = { tone: 'error', text: failure(r) }
    }
  } catch (e) {
    notice = { tone: 'error', text: `Could not reach the inbox: ${e instanceof Error ? e.message : String(e)}`.slice(0, 300) }
  }
  run.busy = false
  await patchUi($, { ...next, pending: null, notice })
  if (focus) await focusTop($, 'list')
}

// B-12/B-13/B-32: send what the pane holds for `id`. The CLI runs once; a press while it runs does nothing.
export async function submitAnswer($: any, id: string, typedNow?: string): Promise<void> {
  if (run.busy) return
  run.busy = true
  const ui = await read($, uiAtom)
  const snap = await read($, inboxAtom)
  const item = snap?.items.find((it) => it.id === id)
  const hasOptions = !!item?.options && item.options.length > 0
  const option = hasOptions ? ui.picked[id] : undefined
  const typed = typedNow ?? ui.draft[id] ?? ''
  if (!option && typed.trim() === '') {
    run.busy = false
    await patchUi($, { notice: { tone: 'error', text: 'Nothing to send: pick an option or type a reply.' } })
    return
  }
  await patchUi($, { pending: id, notice: null })
  const input: AnswerInput = option ? { id, option, note: typed } : { id, text: typed }
  const res = await answerItem($, input)
  run.busy = false
  if (res.ok) {
    await update($, uiAtom, (u) => ({
      ...u,
      pending: null,
      screen: 'list',
      id: null,
      picked: without(u.picked, id),
      draft: without(u.draft, id),
      notice: { tone: 'ok', text: res.message ?? `${id} answered. Sending to the Manager.` },
    }))
    await focusTop($, 'list')
    return
  }
  const text = res.exit === 3 ? res.message : `Could not reach the inbox: ${res.message.split('\n')[0].slice(0, 200)}`
  await update($, uiAtom, (u) => ({ ...u, pending: null, draft: { ...u.draft, [id]: typed }, rev: u.rev + 1, notice: { tone: 'error', text } }))
}
