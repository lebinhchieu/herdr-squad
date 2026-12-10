// The /squads pane: a list screen and a detail screen. Plain Text/Button/Input/Box; every string from the JSON goes
// through `line` (sanitize + oneLine from po-inbox/core). Nothing here runs a command: a press selects or copies.
import type { On } from 'claude-code'

import type { SquadCommand, SquadsTree, SquadsUi } from '../../types'
import { back, copyCommand, patchUi, refresh, scrollTo, select, setFilter, toggle, view } from './actions'
import type { Row, Seg, Style, Target } from './core'
import {
  ago, CHANGE_STYLE, COMMAND_STYLE, DIM_STYLE, fitCells, isOpenKey, line, listRows, localTime, needsTotal, NEEDS_STYLE, NOT_YET_STYLE, resolve,
  rowSegs, sliceSegs, stateWord, STUCK_STYLE, symbolOf, toneOf, widths, windowOf,
} from './core'

const DEFAULT_ROWS = 20
const STRIPE = 'bashMessageBackgroundColor'
const HOVER = 'userMessageBackgroundHover'

// One run of text in its style: theme keys only. The words stay, so colour is never the only signal.
const styled = (T: any, st: Style | undefined, text: string, key: string | number, extra: Record<string, unknown> = {}) => {
  const { Text } = T
  const props: Record<string, unknown> = { ...extra }
  if (st?.color) props.color = st.color
  if (st?.bold) props.bold = true
  if (st?.dim) props.dimColor = true
  return <Text key={key} {...props}>{text}</Text>
}
const runs = (T: any, segs: Seg[]) => segs.map((x, i) => styled(T, x.style, x.text, i))

function sizeOf(e: any): { rows: number; cols: number } {
  const rows = e.props?.scroll?.bodyRows ?? (typeof e.viewport?.rows === 'number' ? e.viewport.rows : DEFAULT_ROWS)
  const cols = e.props?.bodyColumns ?? e.viewport?.columns ?? 80
  return { rows: Math.max(1, Math.floor(rows)), cols: Math.max(10, Math.floor(cols)) }
}

// --- list -------------------------------------------------------------------------------------

function listScreen($: any, e: any, T: any, tree: SquadsTree | null, ui: SquadsUi, error: string | null) {
  const { Box, Text, Button, Input } = T
  const { rows: bodyRows, cols } = sizeOf(e)
  const narrow = cols < 40
  const need = tree ? needsTotal(tree) : 0
  const refreshBtn = <Button key="refresh" hotkey="r" label={narrow ? 'r' : 'Refresh (r)'} onPress={() => { void refresh($) }} />
  const name = ui.squad ? `Squad: ${line(ui.squad)}` : 'Squads'
  const title = need > 0 ? `${name}  ${need} need you` : name
  const header = (
    <Box key="head">
      <Text bold>{fitCells(title, Math.max(6, cols - (narrow ? 5 : 16)))}</Text>
      <Text>{'  '}</Text>
      {refreshBtn}
    </Box>
  )
  // The fixed words come first so a narrow pane cuts the cause, not "nothing was changed".
  const errorRow = error ? (
    <Box key="err" flexDirection="column">
      <Text color="error" wrap="truncate">{fitCells(`⚠ Refresh failed, nothing was changed${tree ? ' (last list kept)' : ''}: ${line(error)}`, cols)}</Text>
      <Button key="retry" label="Try again" onPress={() => { void refresh($) }} />
    </Box>
  ) : null
  const filterRow = ui.isFiltering || ui.filter ? (
    <Input key="filter" label="/ " value={ui.filter} submitLabel="ok" onInput={(v: string) => { void setFilter($, v) }} onSubmit={() => { void patchUi($, { isFiltering: false }) }} />
  ) : (
    <Button key="filter-open" hotkey="f" plain label="/ filter (f)" onPress={() => { void patchUi($, { isFiltering: true }) }} />
  )

  if (!tree) {
    return (
      <Box flexDirection="column">
        {header}
        {errorRow ?? <Text dimColor>{fitCells('Reading .claude/squads …', cols)}</Text>}
      </Box>
    )
  }
  if (tree.squads.length === 0) {
    return (
      <Box flexDirection="column">
        {header}
        {errorRow}
        <Text>No squads here.</Text>
        <Text dimColor wrap="wrap">Start one with /squad:squad-init</Text>
      </Box>
    )
  }

  const rows = listRows(tree, ui)
  const keysLong = 'r refresh · f filter · Tab walks rows · Esc closes'
  const keys = cols >= keysLong.length ? keysLong : cols >= 24 ? 'r refresh · f filter' : 'r · f'
  const footer = <Text key="foot" dimColor wrap="truncate">{fitCells(ui.notice ?? keys, cols)}</Text>
  const footer2 = ui.notice && bodyRows >= 11 ? <Text key="foot2" dimColor wrap="truncate">{fitCells(keys, cols)}</Text> : null
  const chrome = 1 + (errorRow ? 2 : 0) + (filterRow && bodyRows >= 8 ? 1 : 0) + 1 + (footer2 ? 1 : 0)
  const win = windowOf(rows.length, ui.top, bodyRows - chrome)
  const shown = rows.slice(win.from, win.from + win.count)
  const { nameW, nextW } = widths(rows)
  const now = tree.generated

  // Every second row of the whole list (group rows count, absolute index) has the stripe; the row under the pointer has the hover
  // background. Both are theme keys; the engine applies the hover with no hook. The stripe is a Box background, so it fills the width.
  const draw = (r: Row, at: number) => {
    const segs = rowSegs(r, cols, now, nameW, nextW)
    const cut = 2 * r.depth + 1
    const text = segs.map((x) => x.text).join('')
    const lead = text.slice(0, cut)
    const rest = text.slice(cut)
    const restRuns = runs(T, sliceSegs(segs, cut))
    const open = () => {
      if (r.kind === 'group') void toggle($, r.foldKey as string, r.foldKey?.endsWith('/done') === true)
      else void select($, r.path)
    }
    return (
      <Box key={r.key + (r.kind === 'group' ? ':g' : '')} {...(at % 2 === 1 ? { backgroundColor: STRIPE } : {})} hover={{ backgroundColor: HOVER }}>
        {r.foldKey && r.kind !== 'group' ? (
          <Box>
            <Text>{lead.slice(0, -1)}</Text>
            <Button key={`${r.key}:fold`} plain label={lead.slice(-1)} onPress={() => { void toggle($, r.foldKey as string, false) }} />
          </Box>
        ) : <Text>{lead}</Text>}
        <Button key={r.key} plain label={rest} onPress={open}>{restRuns}</Button>
      </Box>
    )
  }

  return (
    <Box flexDirection="column">
      {header}
      {errorRow}
      {bodyRows >= 8 ? filterRow : null}
      {win.above > 0 ? <Button key="above" plain label={`↑ ${win.above} above`} onPress={() => { void scrollTo($, win.from - win.count) }} /> : null}
      {rows.length === 0 ? <Text>{`No match for "${line(ui.filter)}".`}</Text> : shown.map((r, i) => draw(r, win.from + i))}
      {win.below > 0 ? <Button key="below" plain label={`↓ ${win.below} more`} onPress={() => { void scrollTo($, win.from + win.count) }} /> : null}
      {footer}
      {footer2}
    </Box>
  )
}

// --- detail -----------------------------------------------------------------------------------

const CHANGES: Record<string, string> = { read: 'read', writes: 'writes', destructive: 'destructive', starts: 'starts work', varies: 'varies' }

function commandBlock($: any, T: any, c: SquadCommand, cols: number, key: string) {
  const { Box, Text, Button } = T
  const press = (p: any) => { void copyCommand($, c, p?.surface) }
  const dim = c.state === 'wait'
  const word = CHANGES[c.changes] ?? line(c.changes)
  const headText = fitCells(`⧉ ${line(c.label)}  (${word})`, cols)
  const tag = `(${word})`
  const at = headText.endsWith(tag) ? headText.length - tag.length : -1
  const headRuns = at < 0 ? styled(T, undefined, headText, 'h') : [
    styled(T, { bold: true }, headText.slice(0, at), 'a'), styled(T, undefined, '(', 'b'),
    styled(T, CHANGE_STYLE[c.changes] ?? DIM_STYLE, word, 'w'), styled(T, undefined, ')', 'z'),
  ]
  const cmdText = fitCells(`  ${line(c.text)}`, Math.max(cols, 1))
  return (
    <Box key={key} flexDirection="column">
      <Button key={`${key}:head`} plain label={headText} onPress={press}>{headRuns}</Button>
      <Text dimColor wrap="truncate">{fitCells(`  ${line(c.when)}`, cols)}</Text>
      <Button key={`${key}:text`} plain label={cmdText} onPress={press}>{styled(T, COMMAND_STYLE, cmdText, 'cmd')}</Button>
      {dim ? <Text color="warning" wrap="truncate">{fitCells(`  Not yet: ${line(c.reason ?? '')}`, cols)}</Text> : null}
    </Box>
  )
}

function detailScreen($: any, e: any, T: any, tree: SquadsTree, ui: SquadsUi, t: Target) {
  const { Box, Text, Button } = T
  const { cols } = sizeOf(e)
  const n = t.node
  const lines: any[] = []
  const kv = (k: string, v: string, st?: Style) => {
    const full = fitCells(`${k.padEnd(10)} ${line(v)}`, cols)
    lines.push(<Text key={`kv-${k}`} wrap="truncate">{styled(T, undefined, full.slice(0, 11), 'k')}{styled(T, st, full.slice(11), 'v')}</Text>)
  }
  let commands: SquadCommand[]
  let safe = true
  if (n) {
    safe = n.name_safe !== false
    commands = n.commands
    const tone = toneOf(n)
    lines.push(<Text key="state" bold {...(tone.color ? { color: tone.color } : {})} {...(tone.dim ? { dimColor: true } : {})} wrap="truncate">{fitCells(`${symbolOf(n)} ${stateWord(n)}   ${line(t.squad.name)}${t.goal && n.kind === 'scope' ? ` / ${line(t.goal.name)}` : ''}`, cols)}</Text>)
    lines.push(<Text key="name" wrap="truncate">{fitCells(line(n.name), cols)}</Text>)
    if (n.brief) lines.push(<Text key="brief" dimColor wrap="wrap">{line(n.brief)}</Text>)
    if (n.status === 'done' || !n.facts) {
      lines.push(<Text key="closed" dimColor>{`Closed ${localTime(n.closed_at)}. Read the report.`}</Text>)
      if (n.touched) kv('Touched', localTime(n.touched))
    } else {
      const f = n.facts
      kv('Next', n.next_step.text, { color: tone.color, dim: tone.dim })
      kv('Needs you', f.needs_you === null ? '?' : String(f.needs_you), f.needs_you === 0 ? DIM_STYLE : NEEDS_STYLE)
      kv('Stuck', String(f.stuck), f.stuck > 0 ? STUCK_STYLE : DIM_STYLE)
      kv('Tasks', n.unknown.includes('tickets') || f.tasks_total === 0 ? '?' : `${f.tasks_done}/${f.tasks_total}`)
      kv('Last', f.last_active ? `${localTime(f.last_active)} (${((a) => (a === 'now' ? a : `${a} ago`))(ago(f.last_active, tree.generated))})` : '?')
      if (n.touched) kv('Touched', localTime(n.touched))
      kv('Agents', f.agents_working === null ? '?' : String(f.agents_working))
      if (n.unknown.length) kv('Unknown', n.unknown.join(', '))
    }
  } else {
    commands = t.squad.commands
    lines.push(<Text key="state" bold wrap="truncate">{fitCells(`squad   ${line(t.squad.name)}`, cols)}</Text>)
    if (t.squad.flat) lines.push(<Text key="flat">{line(t.squad.message ?? 'flat squad: not supported')}</Text>)
    else kv('Needs you', String(t.squad.needs_you))
  }

  const children: any[] = []
  if (n && n.kind === 'goal' && n.scopes.length) {
    const sub = n.scopes.map((x): Row => ({ key: `${t.squad.name}/goal:${n.name}/scope:${x.name}`, path: [t.squad.name, `goal:${n.name}`, `scope:${x.name}`], kind: 'scope', depth: 0, squad: t.squad, node: x, label: x.name, done: x.status === 'done' }))
    const { nameW, nextW } = widths(sub)
    children.push(<Text key="scopes-h" bold>Scopes</Text>)
    for (const r of sub) children.push(<Button key={r.key} plain label={rowSegs(r, cols, tree.generated, nameW, nextW).map((x) => x.text).join('')} onPress={() => { void select($, r.path) }}>{runs(T, rowSegs(r, cols, tree.generated, nameW, nextW))}</Button>)
  }

  const mine = commands.filter((c) => c.group !== 'team')
  const team = commands.filter((c) => c.group === 'team')
  const body: any[] = []
  if (!safe) body.push(<Text key="unsafe" color="warning" wrap="wrap">Name not safe for a command: rename the folder</Text>)
  else {
    body.push(<Text key="cmds-h" bold>Commands</Text>)
    mine.forEach((c, i) => body.push(commandBlock($, T, c, cols, `c${i}:${c.id}`)))
    if (team.length) {
      const key = `team:${[...(ui.path)].join('/')}`
      const open = isOpenKey(ui, key, true)
      body.push(<Button key="team" plain label={`${open ? '▾' : '▸'} Run by the team (${team.length})`} onPress={() => { void toggle($, key, true) }} />)
      if (open) team.forEach((c, i) => body.push(commandBlock($, T, c, cols, `t${i}:${c.id}`)))
    }
  }

  const footer = ui.notice ? <Text key="foot" dimColor wrap="wrap">{line(ui.notice)}</Text> : <Text key="foot" dimColor>Press a command to copy it. Esc or b goes back.</Text>
  return (
    <Box flexDirection="column">
      <Button key="back" hotkey="b" label="← Back (b)" onPress={() => { void back($) }} />
      {lines}
      {children}
      {body}
      {footer}
    </Box>
  )
}

// --- the pane ---------------------------------------------------------------------------------

async function renderPane($: any, e: any) {
  const T = $.ui.resolve(e) as any
  const { ui, tree, error } = await view($)
  if (tree && ui.path.length) {
    const t = resolve(tree, ui.path)
    if (t) return detailScreen($, e, T, tree, ui, t)
  }
  return listScreen($, e, T, tree, ui, error)
}

export function registerUi(on: On): void {
  on('ui.render', { component: 'Pane', requestId: 'squads' }, renderPane).catch(($: any, e: any, next: any) => next(e))
}
