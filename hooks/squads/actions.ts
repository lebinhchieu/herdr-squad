// Everything of the /squads mod that touches `$`. The only process is the plugin's own bin/squad-tree, run by argv
// (no shell) for data. A press on a row or a command never starts a process and never writes a file: it only copies.
import { atom, read, update } from 'claude-code'

import type { SquadCommand, SquadsTree, SquadsUi } from '../../types'
import { line, noticeCopied, noticeFailed, parseTree } from './core'

export const PANE = 'squads'
const REFRESH_MS = 10000
const CLI_TIMEOUT_MS = 20000

export const FRESH_UI: SquadsUi = { isOpen: false, path: [], folded: [], filter: '', top: 0, isFiltering: false, notice: null, squad: null }

// `shape` declines a value an earlier version of these fields stored (it outlives a reload).
export const treeAtom = atom({ plugin: 'squad', key: 'squadsTree' } as const, null as SquadsTree | null, { shape: 'squads-tree-1' })
export const errorAtom = atom({ plugin: 'squad', key: 'squadsError' } as const, null as string | null, { shape: 'squads-error-1' })
export const uiAtom = atom({ plugin: 'squad', key: 'squadsUi' } as const, FRESH_UI, { shape: 'squads-ui-2' })

// Module state: one load of the mod. A reload starts it over (the atoms stay).
// `treeSquad` is the squad the stored tree was read for (null = every squad, undefined = not known since this load).
const run = { isPending: false, timer: undefined as { cancel: () => void } | undefined, isCommandRegistered: false, isSwitched: false, treeSquad: undefined as string | null | undefined }

export const cliArgv = (root: string, squad: string | null = null): string[] => ['python3', `${root}/bin/squad-tree`, '--json', ...(squad ? ['--squad', squad] : [])]

// The session's squad: the last part of SQUAD_DIR (po-inbox's homeOf reads its env the same way). Null in a plain session.
export async function squadOf($: any): Promise<string | null> {
  const dir = await $.env.get('SQUAD_DIR')
  if (!dir) return null
  const name = String(dir).split(/[\\/]+/).filter(Boolean).pop()
  return name || null
}

function failure(r: { exitCode: number; stdout: string; stderr: string }): string {
  const said = line((r.stderr || r.stdout).trim().split('\n')[0] ?? '').slice(0, 300)
  return said || `squad-tree exited ${r.exitCode}`
}

// One data run. A crash, a non-zero exit, bad JSON or another version keeps the last good tree and sets the error.
export async function refresh($: any): Promise<boolean> {
  if (run.isPending) return false
  run.isPending = true
  try {
    // /squads and /squad may switch while a run is out (openPane sets `isSwitched`): that run's answer, tree or error,
    // is dropped and one more is read for the new squad.
    for (let tries = 0; ; tries++) {
      run.isSwitched = false
      const squad = (await read($, uiAtom)).squad
      let failed: Error | null = null
      let tree: SquadsTree | null = null
      try {
        const r = await $.process.run(cliArgv($.plugin.root, squad), { timeoutMs: CLI_TIMEOUT_MS })
        if (r.exitCode !== 0) throw new Error(`squad-tree failed: ${failure(r)}`)
        const parsed = parseTree(r.stdout)
        if (!parsed.ok) throw new Error(parsed.error)
        tree = parsed.tree
      } catch (e) {
        failed = e instanceof Error ? e : new Error(String(e))
      }
      if ((run.isSwitched || (await read($, uiAtom)).squad !== squad) && tries < 2) continue
      if (failed) throw failed
      run.treeSquad = squad
      await update($, treeAtom, () => tree)
      await update($, errorAtom, () => null)
      if (run.isSwitched && tries < 2) continue
      return true
    }
  } catch (e) {
    try {
      await update($, errorAtom, () => (e instanceof Error ? e.message : String(e)))
    } catch {
      // best effort: a hook must not throw
    }
    return false
  } finally {
    run.isPending = false
  }
}

export async function start($: any): Promise<void> {
  if (!run.isCommandRegistered) {
    run.isCommandRegistered = true
    await $.command.register({ name: 'squads', description: 'List every squad, goal and scope, with the next step and commands to copy' })
    await $.command.register({ name: 'squad', description: "List this session's squad: goals, scopes, next step" })
  }
  if (run.timer) run.timer.cancel()
  // The tick runs the data command only while the pane is open and no run is pending.
  run.timer = $.clock.every(REFRESH_MS, async () => {
    const ui = await read($, uiAtom)
    if (ui.isOpen) void refresh($)
  })
  // One background data run at session start, so the first /squads finds a tree (a run only: no file is written).
  void refresh($)
}

// `squad` null: every squad (/squads). A name: that squad only (/squad). A tree read for the other one is dropped, not shown.
export async function openPane($: any, squad: string | null = null): Promise<void> {
  if (run.treeSquad !== squad) {
    await update($, treeAtom, () => null)
    await update($, errorAtom, () => null)
  }
  const was = (await read($, uiAtom)).squad
  await update($, uiAtom, (ui) => ({ ...ui, isOpen: true, path: [], notice: null, squad }))
  if (was !== squad) run.isSwitched = true
  await $.ui.open({ id: PANE, title: squad ? `Squad: ${squad}` : 'Squads', focus: true, closeOnEscape: true, rows: 18 })
  void refresh($)
}

export const NOT_IN_SQUAD = '/squad works in a squad session. /squads lists every squad.'

// /squad: the pane for this session's squad; a plain session gets one line and no pane, no process.
export async function openSquadPane($: any): Promise<void> {
  const squad = await squadOf($)
  if (!squad) {
    try {
      await $.ui.toast(NOT_IN_SQUAD)
    } catch {
      // best effort: a hook must not throw
    }
    return
  }
  await openPane($, squad)
}

export async function view($: any): Promise<{ ui: SquadsUi; tree: SquadsTree | null; error: string | null }> {
  return { ui: await read($, uiAtom), tree: await read($, treeAtom), error: await read($, errorAtom) }
}

export async function patchUi($: any, patch: Partial<SquadsUi>): Promise<void> {
  await update($, uiAtom, (ui) => ({ ...ui, ...patch }))
}

export async function select($: any, path: string[]): Promise<void> {
  await patchUi($, { path, notice: null })
}

export async function back($: any): Promise<void> {
  await patchUi($, { path: [], notice: null })
}

export async function scrollTo($: any, top: number): Promise<void> {
  await patchUi($, { top: Math.max(0, top) })
}

export async function toggle($: any, key: string, startsClosed: boolean): Promise<void> {
  const k = startsClosed ? `+${key}` : key
  await update($, uiAtom, (ui) => ({ ...ui, folded: ui.folded.includes(k) ? ui.folded.filter((x) => x !== k) : [...ui.folded, k] }))
}

export async function setFilter($: any, filter: string): Promise<void> {
  await patchUi($, { filter: line(filter), top: 0 })
}

// The only thing a command press does: copy the text from the JSON, and say whether it worked.
export async function copyCommand($: any, c: SquadCommand, surface: unknown): Promise<void> {
  let ok = false
  try {
    ok = (await $.ui.copy({ text: c.text, surface })).isCopied === true
  } catch {
    ok = false
  }
  await patchUi($, { notice: ok ? noticeCopied(c) : noticeFailed() })
}
