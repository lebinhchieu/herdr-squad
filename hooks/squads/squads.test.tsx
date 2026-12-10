import { expect, test } from 'claude-code/testing'

import { EMPTY, TREE } from './fixtures'
import { parseTree, windowOf } from './core'
import { boot, KEYS, pane } from './testkit'
import { dumpStyled, dumpText } from './textdump'

const J = (v: unknown) => JSON.stringify(v)
const copy = <T,>(v: T): any => JSON.parse(JSON.stringify(v))
const PLUGIN = (t: any): any => t.squads.find((s: any) => s.name === 'plugin')
// A tree with herdr unreadable: agents_working null and rule 1 on an open scope (own copy: the fixture file may change).
const HERDR_DOWN = () => {
  const t = copy(TREE)
  const sc = PLUGIN(t).goals[0].scopes[1]
  sc.facts.agents_working = null
  sc.next_step = { rule: 1, text: 'Cannot read agents: open board' }
  return t
}

async function open($: any, on: any, tree: unknown, cols = 100, rows = 30, command = 'squads', env: Record<string, string> = {}) {
  const w = await boot($, on, typeof tree === 'string' ? tree : J(tree), env)
  await $.command.run({ command, args: '' })
  await w.clock.settle()
  const ui = await $.ui.mount(pane('terminal', cols, rows))
  const text = async () => dumpText(await ui.drawn(), cols)
  const press = (key: string) => $.ui.press({ ...KEYS, key, surface: 'terminal' })
  return { w, ui, text, press }
}

test('parseTree takes the fixtures and refuses version 2, bad JSON and a missing squads list', () => {
  expect(parseTree(J(TREE)).ok).toBe(true)
  expect(parseTree(J(EMPTY)).ok).toBe(true)
  expect(parseTree(J({ ...copy(TREE), version: 2 })).ok).toBe(false)
  expect(parseTree('{not json').ok).toBe(false)
  expect(parseTree(J({ version: 1 })).ok).toBe(false)
})

test('opening runs squad-tree by argv with no shell and no repo, and lists squad, goal, scopes, needs you and next step', async ($, on) => {
  const { w, text } = await open($, on, TREE)
  const out = await text()
  expect(w.runs[0]).toEqual(['python3', expect.stringMatching(/bin\/squad-tree$/), '--json'])
  for (const s of ['plugin', 'g1', 'api', 'ui', 'needs 2', 'Answer 2 questions in api', '2 need you']) expect(out).toContain(s)
  expect(w.opened[0].id).toBe('squads')
})

test('a failed refresh keeps the last good list and shows one error line', async ($, on) => {
  const { w, text, press } = await open($, on, TREE)
  w.reply = { exitCode: 1, stdout: '', stderr: 'boom' }
  await press('refresh')
  const out = await text()
  expect(out).toContain('squad-tree failed: boom')
  expect(out).toContain('Answer 2 questions in api')
  w.reply = { exitCode: 0, stdout: J({ ...copy(TREE), version: 2 }), stderr: '' }
  await press('refresh')
  expect(await text()).toContain('version 2')
  expect(await text()).toContain('g1')
})

test('refresh: a tick while the pane is open runs once; no run while it is closed', async ($, on) => {
  const { w } = await open($, on, TREE)
  const n = w.runs.length
  await w.clock.advance(10000)
  expect(w.runs.length).toBe(n + 1)
  await w.clock.advance(10000)
  expect(w.runs.length).toBe(n + 2)
})

test('refresh: the pane never opened: one run at session start, argv of squad-tree only, then no more', async ($, on) => {
  const w = await boot($, on, J(TREE))
  await w.clock.settle()
  await w.clock.advance(60000)
  expect(w.runs).toEqual([['python3', expect.stringMatching(/bin\/squad-tree$/), '--json']])
  expect(w.fsCalls).toBe(0)
})

test('the run at session start fills the tree: the first /squads draws it while its own run is still pending', async ($, on) => {
  const w = await boot($, on, J(TREE))
  await w.clock.settle()
  w.gate = new Promise<void>(() => {})
  await $.command.run({ command: 'squads', args: '' })
  const ui = await $.ui.mount(pane('terminal', 100, 30))
  const out = dumpText(await ui.drawn(), 100)
  expect(out).toContain('Answer 2 questions in api')
  expect(out).not.toContain('Reading')
})

test('a command press copies exactly the JSON text, shows it on screen, and starts no process and writes no file', async ($, on) => {
  const { w, text, press } = await open($, on, TREE)
  await press('plugin/goal:g1')
  const g1 = PLUGIN(TREE).goals[0]
  const board = g1.commands.find((c: any) => c.id === 'board') as any
  expect(await text()).toContain(board.text)
  const runs = w.runs.length
  for (const i of g1.commands.keys()) await press(`c${i}:${g1.commands[i].id}:head`)
  expect(w.copies.map((c: any) => c.text)).toEqual(g1.commands.map((c: any) => c.text))
  expect(await text()).toContain('copied: ')
  expect(w.runs.length).toBe(runs)
  expect(w.fsCalls).toBe(0)
  w.copied = false
  await press('c3:board:head')
  const out = await text()
  expect(out).toContain('copy failed')
  expect(out).not.toContain('copied:')
  expect(out).toContain(board.text)
})

test('detail: a goal lists scopes and commands, a wait command shows its reason, done shows Board and Report, back keeps the list', async ($, on) => {
  const { text, press } = await open($, on, TREE)
  await press('plugin/goal:g1')
  let out = await text()
  for (const s of ['Scopes', 'api', 'Resume', 'Not yet: agents are working', 'Board', 'New scope', '<text>']) expect(out).toContain(s)
  await press('back')
  expect(await text()).toContain('Answer 2 questions in api')
  await press('plugin/done')
  await press('plugin/scope:tiny')
  out = await text()
  expect(out).toContain('Board')
  expect(out).toContain('Retire')
  expect(out).not.toContain('Resume')
  expect(out).toContain('Closed ')
})

test('unreadable agents show ? and the next step says it', async ($, on) => {
  const out = await (await open($, on, HERDR_DOWN())).text()
  expect(out).toContain('Cannot read agents: open board')
  expect(out).toContain('?w')
})

test('an empty tree says No squads here', async ($, on) => {
  expect(await (await open($, on, EMPTY)).text()).toContain('No squads here.')
})

test('text from the JSON is stripped of escape sequences and control characters', async ($, on) => {
  const t = copy(TREE)
  PLUGIN(t).goals[0].name = 'g\x1b[31m1'
  PLUGIN(t).goals[0].brief = 'b\x1b]0;x\x07rief'
  PLUGIN(t).goals[0].next_step.text = 'Ans\x1b[2Jwer'
  PLUGIN(t).goals[0].commands[0].reason = 'wa\x1b[0mit'
  const { text, press } = await open($, on, t)
  expect(await text()).not.toMatch(/\x1b|\x07/)
  expect(await text()).not.toContain('[31m')
  await press('plugin/goal:g\x1b[31m1')
  expect(await text()).not.toMatch(/\x1b|\x07/)
})

for (const rows of [6, 11, 40]) {
  for (const cols of [40, 60, 100]) {
    test(`layout ${rows} rows x ${cols} columns: name and next step stay, nothing is wider than the pane, the rest is counted`, async ($, on) => {
      const { text } = await open($, on, TREE, cols, rows)
      const out = await text()
      const ls = out.split('\n')
      expect(ls.every((l) => [...l].length <= cols)).toBe(true)
      expect(ls.length).toBeLessThanOrEqual(rows)
      expect(out).toContain('plugin')
      expect(out).toContain('g1')
      if (rows >= 11 && cols >= 60) expect(out).toContain('needs 2')
      const more = out.match(/↓ (\d+) more/)
      if (rows === 6) expect(more).not.toBeNull()
      if (rows === 40) expect(more).toBeNull()
    })
  }
}

test('layout on a second surface (desktop) keeps name and next step and counts the rest', async ($, on) => {
  const w = await boot($, on, J(TREE))
  await $.command.run({ command: 'squads', args: '' })
  await w.clock.settle()
  const ui = await $.ui.mount(pane('desktop', 46, 8))
  const out = dumpText(await ui.drawn(), 46)
  expect(out).toContain('g1')
  expect(out).toContain('Answer')
  expect(out).toMatch(/↓ \d+ more/)
  expect(out.split('\n').every((l) => [...l].length <= 46)).toBe(true)
})

test('refresh: a tick while a run is pending starts no second run', async ($, on) => {
  const { w, press } = await open($, on, TREE)
  const n = w.runs.length
  let release: () => void = () => {}
  const gate = new Promise<void>((r) => { release = r })
  w.gate = gate
  void press('refresh')
  await w.clock.advance(10000)
  await w.clock.advance(10000)
  expect(w.runs.length).toBe(n + 1)
  release()
  await w.clock.settle()
})

test('back keeps the list position and the folds', async ($, on) => {
  const many = copy(TREE)
  for (let i = 0; i < 30; i++) {
    const sc = copy(PLUGIN(many).scopes[0])
    sc.name = `lone${i}`
    PLUGIN(many).scopes.push(sc)
  }
  const { text, press } = await open($, on, many, 100, 11)
  await press('plugin/goal:g1:fold')
  await press('below')
  const before = await text()
  expect(before).toContain('↑ ')
  const first = before.split('\n').find((l) => l.includes('lone'))!
  await press(`plugin/scope:${first.match(/lone\d+/)![0]}`)
  await press('back')
  expect(await text()).toBe(before)
})

test('a refresh with new data changes the numbers and keeps the folds', async ($, on) => {
  const { w, text, press } = await open($, on, TREE)
  await press('plugin/goal:g1:fold')
  const folded = await text()
  expect(folded).not.toContain('Answer 2 questions   ')
  const next = copy(TREE)
  PLUGIN(next).goals[0].facts.tasks_done = 5
  w.reply = { exitCode: 0, stdout: J(next), stderr: '' }
  await press('refresh')
  const out = await text()
  expect(out).toContain('5/7')
  expect(out).not.toMatch(/^\s+● api/m)
})

test('windowOf counts the rows above and below', () => {
  expect(windowOf(10, 0, 4)).toEqual({ from: 0, count: 3, above: 0, below: 7 })
  expect(windowOf(10, 3, 4)).toEqual({ from: 3, count: 2, above: 3, below: 5 })
  expect(windowOf(3, 0, 4)).toEqual({ from: 0, count: 3, above: 0, below: 0 })
})

// A tree for /squad: the repo has two squads, `squad-tree --squad plugin` prints only the first.
const ONE = () => ({ ...copy(TREE), squads: copy(TREE).squads.filter((x: any) => x.name === 'plugin') })
const SQUAD_ENV = { SQUAD_DIR: '/work/repo/.claude/squads/plugin' }

test('/squad: SQUAD_DIR names the squad; the pane is titled Squad: plugin and runs squad-tree --json --squad plugin (AC1)', async ($, on) => {
  const { w, text } = await open($, on, ONE(), 100, 30, 'squad', SQUAD_ENV)
  const out = await text()
  expect(w.runs[w.runs.length - 1]).toEqual(['python3', expect.stringMatching(/bin\/squad-tree$/), '--json', '--squad', 'plugin'])
  expect(w.opened[0]).toMatchObject({ id: 'squads', title: 'Squad: plugin' })
  expect(out).toContain('Squad: plugin')
  expect(out).toContain('g1')
  expect(out).not.toContain('old-flat')
})

test('/squad in a plain session: one notice, no pane, no squad-tree run (AC3)', async ($, on) => {
  const w = await boot($, on, J(TREE))
  await w.clock.settle()
  const before = w.runs.length
  await $.command.run({ command: 'squad', args: '' })
  await w.clock.settle()
  expect(JSON.stringify(w.toasts)).toContain('/squad works in a squad session. /squads lists every squad.')
  expect(w.toasts.length).toBe(1)
  expect(w.opened).toEqual([])
  expect(w.runs.length).toBe(before)
})

test('/squads after /squad runs squad-tree with no --squad and lists every squad again (AC2, AC4)', async ($, on) => {
  const { w, ui } = await open($, on, ONE(), 100, 30, 'squad', SQUAD_ENV)
  w.reply = { exitCode: 0, stdout: J(TREE), stderr: '' }
  await $.command.run({ command: 'squads', args: '' })
  await w.clock.settle()
  const out = dumpText(await ui.drawn(), 100)
  expect(w.runs[w.runs.length - 1]).toEqual(['python3', expect.stringMatching(/bin\/squad-tree$/), '--json'])
  expect(w.opened[1].title).toBe('Squads')
  expect(out).toContain('old-flat')
  expect(out).not.toContain('Squad: plugin')
})

test('/squad while a /squads run is out: that run is dropped and one more is read with --squad', async ($, on) => {
  const w = await boot($, on, J(TREE), SQUAD_ENV)
  await w.clock.settle()
  let release = () => {}
  w.gate = new Promise<void>((r) => { release = r })
  const before = w.runs.length
  await $.command.run({ command: 'squads', args: '' })
  await $.command.run({ command: 'squad', args: '' })
  w.reply = { exitCode: 0, stdout: J(ONE()), stderr: '' }
  w.gate = null
  release()
  await w.clock.settle()
  expect(w.runs.slice(before).map((a) => a.slice(2))).toEqual([['--json'], ['--json', '--squad', 'plugin']])
  const ui = await $.ui.mount(pane('terminal', 100, 30))
  const out = dumpText(await ui.drawn(), 100)
  expect(out).toContain('Squad: plugin')
  expect(out).not.toContain('old-flat')
})

test('a state the previous shape wrote is declined', async ($, on) => {
  on('state.get', () => ({ value: { value: { old: true }, version: 1 } }))
  const w = await boot($, on, J(TREE))
  const ui = await $.ui.mount(pane('terminal', 80, 20))
  expect(dumpText(await ui.drawn(), 80)).toContain('Squads')
  void w
})

test('styles: each state has its tone in list and detail; theme keys only; the words stay', async ($, on) => {
  const { ui, press, text } = await open($, on, TREE)
  const list = dumpStyled(await ui.drawn())
  for (const s of ['‹warning bold: ●›', '‹warning bold: needs 2›', '‹dim: ○›', '‹success: ✔›', '‹error bold: ▲›', '‹error bold: stuck 1›']) expect(list).toContain(s)
  expect(list).not.toMatch(/#[0-9a-fA-F]{3,6}/)
  const plain = await text()
  await press('plugin/goal:g1')
  const detail = dumpStyled(await ui.drawn())
  for (const s of ['‹warning bold: ● needs you', '‹bold: Commands›', '‹ide: ', '‹success: read›', '‹warning bold: 2›']) expect(detail).toContain(s)
  expect(detail).toContain('‹warning:   Not yet: agents are working›')
  expect(plain).toContain('needs 2')
})

test('list: every second row has the stripe, every row the hover; the stripe follows the absolute index, not the window', async ($, on) => {
  const { ui } = await open($, on, TREE)
  const rows = dumpStyled(await ui.drawn()).split('\n').filter((l) => l.includes('hover='))
  expect(rows.length).toBeGreaterThan(2)
  rows.forEach((l, i) => {
    expect(l).toContain('hover=userMessageBackgroundHover')
    expect(l.includes('bg=bashMessageBackgroundColor')).toBe(i % 2 === 1)
  })
})

test('list: scrolling keeps the stripe of each row', async ($, on) => {
  const { ui, press } = await open($, on, TREE, 100, 9)
  const striped = (d: string) => new Map(d.split('\n').filter((l) => l.includes('hover=')).map((l) => [l.replace(/^\{[^}]*\} /, ''), l.includes('bg=')] as const))
  const before = striped(dumpStyled(await ui.drawn()))
  await press('below')
  const after = striped(dumpStyled(await ui.drawn()))
  const common = [...after.keys()].filter((k) => before.has(k))
  expect(common.length).toBeGreaterThan(0)
  for (const k of common) expect(after.get(k)).toBe(before.get(k))
  expect(after.size).toBeGreaterThan(0)
})
