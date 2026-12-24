// 未決事項の試験：伺いで終わった返答だけが未決事項に載る
import { expect, mock, test } from 'claude-code/testing'
import type { TestBody } from 'claude-code/testing'

const PANE = { plugin: 'senmu-panel', component: 'Pane', requestId: 'senmu-panel' } as const

// 試験の中の置き場の名前をそろえる（Windows は「/h/…」を「C:\h\…」に書き換えるため、どちらも「/h/…」として扱う）
const key = (p: string) => p.replace(/\\/g, '/').replace(/^[A-Za-z]:/, '')

test('伺いで終わると未決事項に載る', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  on('turn.complete', ($, e) => ({ text: e.answer }))
  // ファイルの読み書きは、試験の中だけの入れ物で代わりに受ける
  mock.env(on, { HOME: '/h' })
  const files = new Map<string, string>()
  on('fs.exists', ($, e) => ({ value: files.has(key(e.path)) }))
  on('fs.read', ($, e) => ({ value: files.get(key(e.path)) ?? '' }))
  on('fs.write', ($, e) => {
    files.set(key(e.path), e.text)
    return { value: undefined }
  })
  await $.turn.complete({
    answer: '設計がまとまりました。\n\nこの設計で作ってよろしいでしょうか。',
    durationMs: 1,
    isAborted: false,
    turnId: 't1',
    reason: 'answer',
  })
  // 右側の窓の〔未決事項〕に1件と出る
  const pane = await $.ui.mount({ ...PANE, surface: 'terminal', props: {} as never })
  expect((await pane.find({ key: 'tab-pending' }))?.text).toBe('未決事項 1')
  await pane.unmount()

  // 私がファイルから伺いを外すと、次の返答の終わりに一覧から消える
  files.set('/h/.claude/state/senmu-pending.json', '[]\n')
  await $.turn.complete({ answer: '承知しました。', durationMs: 1, isAborted: false, turnId: 't3', reason: 'answer' })
  const pane2 = await $.ui.mount({ ...PANE, surface: 'terminal', props: {} as never })
  expect((await pane2.find({ key: 'tab-pending' }))?.text).toBe('未決事項 0')
  await pane2.unmount()
})

test('伺いでない返答は未決事項に載らない', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  on('turn.complete', ($, e) => ({ text: e.answer }))
  // ファイルの読み書きは、試験の中だけの入れ物で代わりに受ける
  mock.env(on, { HOME: '/h' })
  const files = new Map<string, string>()
  on('fs.exists', ($, e) => ({ value: files.has(key(e.path)) }))
  on('fs.read', ($, e) => ({ value: files.get(key(e.path)) ?? '' }))
  on('fs.write', ($, e) => {
    files.set(key(e.path), e.text)
    return { value: undefined }
  })
  await $.turn.complete({
    answer: '9月は68回です。',
    durationMs: 1,
    isAborted: false,
    turnId: 't2',
    reason: 'answer',
  })
  // 未決事項は0件のまま
  const pane = await $.ui.mount({ ...PANE, surface: 'terminal', props: {} as never })
  expect((await pane.find({ key: 'tab-pending' }))?.text).toBe('未決事項 0')
  await pane.unmount()
})

test('入力欄の上に〔保存3点〕〔横で質問〕〔控え帳〕がいつも出る', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ plugin: 'senmu-panel', component: 'AbovePrompt', surface, props: { hasSurvey: false } as never })
    expect((await ui.find({ key: 'save' }))?.text).toBe('保存3点')
    expect((await ui.find({ key: 'open-ask' }))?.text).toBe('横で質問')
    expect((await ui.find({ key: 'open-notes' }))?.text).toBe('控え帳')
    await ui.unmount()
  }
})

test('控え帳についての伺いは未決事項に入れない', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  on('turn.complete', ($, e) => ({ text: e.answer }))
  mock.env(on, { HOME: '/h' })
  const files = new Map<string, string>()
  on('fs.exists', ($, e) => ({ value: files.has(key(e.path)) }))
  on('fs.read', ($, e) => ({ value: files.get(key(e.path)) ?? '' }))
  on('fs.write', ($, e) => {
    files.set(key(e.path), e.text)
    return { value: undefined }
  })
  await $.turn.complete({
    answer: '控え帳のテストの2件を消します。\n\nよろしいでしょうか。',
    durationMs: 1,
    isAborted: false,
    turnId: 't4',
    reason: 'answer',
  })
  const pane = await $.ui.mount({ ...PANE, surface: 'terminal', props: {} as never })
  expect((await pane.find({ key: 'tab-pending' }))?.text).toBe('未決事項 0')
  await pane.unmount()
})


// 起動時の取り込みの試験で使う入れ物（ファイルと git の呼び出しを試験の中だけで受ける）
//   updates＝リポジトリごとに取り込む更新の件数／failed＝取り込みに失敗させるリポジトリ
function mockPull(
  on: Parameters<TestBody>[1],
  opts: {
    updates?: Record<string, number>
    failed?: string[]
    env?: Record<string, string>
    // フォルダの中身を試験ごとに返す（undefined なら下のリポジトリの一覧）
    list?: (dir: string, files: Map<string, string>) => unknown[] | undefined
  } = {},
) {
  mock.env(on, { HOME: '/h', ...opts.env })
  // 会話の開始・/panel の登録・やり取りの回数（まだ0回）を試験の中で受ける
  on('session.start', ($, e) => ({ cwd: e.cwd }))
  on('command.register', ($, e) => ({ value: { command: e.name } }))
  on('session.turns', () => ({ value: 0 }))
  on('ui.toast', () => ({ value: undefined }))
  const files = new Map<string, string>()
  const git: string[] = []
  on('fs.exists', ($, e) => ({ value: files.has(key(e.path)) || /\/(mino-sakura-hq|dotfiles)\/\.git$/.test(key(e.path)) }))
  on('fs.read', ($, e) => ({ value: files.get(key(e.path)) ?? '' }))
  on('fs.write', ($, e) => {
    files.set(key(e.path), e.text)
    return { value: undefined }
  })
  on('fs.list', ($, e) => ({
    value: (opts.list?.(key(e.path ?? ''), files) ?? [
      { name: 'mino-sakura-hq', kind: 'dir', size: 0, mtimeMs: 0 },
      { name: 'dotfiles', kind: 'dir', size: 0, mtimeMs: 0 },
      { name: '.claude', kind: 'dir', size: 0, mtimeMs: 0 },
    ]) as never,
  }))
  on('process.run', ($, e) => {
    const repo = key(e.argv[2] ?? '').split('/').pop() ?? ''
    const ok = (stdout: string) => ({ value: { exitCode: 0, stdout, stderr: '' } as never })
    if (e.argv.includes('rev-parse')) return ok('abc123\n')
    if (e.argv.includes('rev-list')) return ok(`${opts.updates?.[repo] ?? 0}\n`)
    git.push(`${repo}:pull`)
    if (opts.failed?.includes(repo)) {
      return { value: { exitCode: 128, stdout: '', stderr: 'fatal: Cannot fast-forward to multiple branches.\n' } as never }
    }
    return ok('')
  })
  return { files, git }
}

test('その日の最初の起動で全リポジトリを取り込み、同じ日の2回目はしない', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  const { files, git } = mockPull(on)
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  expect(git).toEqual(['mino-sakura-hq:pull', 'dotfiles:pull'])
  expect(files.get('/h/.claude/state/senmu-pull-result.txt')?.includes('取り込み済み 2件')).toBe(true)
  git.length = 0
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  expect(git.length).toBe(0)
})

test('成功だけの日も、全リポジトリの結果をリポジトリ名ごとに最初の依頼に添える', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  mockPull(on, { updates: { 'mino-sakura-hq': 3 } })
  on('prompt.submit', ($, e) => ({ text: e.text, context: e.context }))
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  // 最初の依頼に、私あての知らせ（専務の画面には出ない）として添わる。2回目の依頼には添えない
  const r1 = await $.prompt.submit({ text: '定例業務' } as never)
  const note = (r1.context ?? []).join('\n')
  expect(note.includes('最新の取り込み：mino-sakura-hq 更新3件を取り込み／dotfiles 変更なし')).toBe(true)
  expect(note.includes('成功だけの日も必ず書く')).toBe(true)
  const r2 = await $.prompt.submit({ text: '次の依頼' } as never)
  expect((r2.context ?? []).length).toBe(0)
})

test('失敗したリポジトリは原因の文と、原因を調べる指示を添える', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  mockPull(on, { failed: ['dotfiles'] })
  on('prompt.submit', ($, e) => ({ text: e.text, context: e.context }))
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  const r1 = await $.prompt.submit({ text: '定例業務' } as never)
  const note = (r1.context ?? []).join('\n')
  expect(note.includes('mino-sakura-hq 変更なし／dotfiles 失敗（fatal: Cannot fast-forward to multiple branches.）')).toBe(true)
  expect(note.includes('失敗したリポジトリ（dotfiles）は、原因を調べて')).toBe(true)
})

test('起動した時点で、取り込みの結果を入力欄の上の帯に出す', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  mockPull(on, { updates: { 'mino-sakura-hq': 3 } })
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ plugin: 'senmu-panel', component: 'AbovePrompt', surface, props: { hasSurvey: false } as never })
    expect((await ui.find({ type: 'Text', text: /^最新の取り込み：/ }))?.text).toBe('最新の取り込み：mino-sakura-hq 更新3件を取り込み／dotfiles 変更なし')
    expect((await ui.find({ key: 'save' }))?.text).toBe('保存3点')
    await ui.unmount()
  }
})

test('取り込みの結果は〔消す〕を押すと帯から消え、ボタンは残る', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  mockPull(on, { updates: { 'mino-sakura-hq': 2 } })
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ plugin: 'senmu-panel', component: 'AbovePrompt', surface: 'terminal', props: { hasSurvey: false } as never })
  expect(await ui.find({ type: 'Text', text: /^最新の取り込み：/ })).toBeTruthy()
  await ui.press({ key: 'pull-hide' })
  await ui.unmount()
  const ui2 = await $.ui.mount({ plugin: 'senmu-panel', component: 'AbovePrompt', surface: 'terminal', props: { hasSurvey: false } as never })
  expect(await ui2.find({ type: 'Text', text: /^最新の取り込み：/ })).toBeFalsy()
  expect((await ui2.find({ key: 'save' }))?.text).toBe('保存3点')
  await ui2.unmount()
})

test('自動の実行（claude -p）では取り込まず、今日は済みの印も付けない', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  const { files, git } = mockPull(on, { env: { CLAUDE_CODE_ENTRYPOINT: 'sdk-cli' } })
  await $.session.start({ cwd: '/h/test2', surface: null, isInteractive: false })
  expect(git.length).toBe(0)
  expect(files.has('/h/.claude/state/senmu-pull-day.txt')).toBe(false)
})

test('起動時の設定のフック（定例業務の表づくり）より先に取り込みを済ませる', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  const { git } = mockPull(on, { updates: { 'mino-sakura-hq': 14 } })
  // 試験の中のこのフックが、操作盤より下で動く設定のフック（teirei-alert.sh）の代わり。動いた時点の取り込みを控える
  const seenBySettingsHook: string[] = []
  on('classic.SessionStart', ($, e) => {
    seenBySettingsHook.push(...git)
    return {}
  })
  await $.classic.SessionStart({ source: 'startup' } as never)
  expect(seenBySettingsHook).toEqual(['mino-sakura-hq:pull', 'dotfiles:pull'])
  // そのあとの会話の始まりでは、同じ日なので取り込み直さない
  git.length = 0
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  expect(git.length).toBe(0)
})

// 考える強さの試験で使う入れ物：モデルに送る役の代わりを置き、送った強さを控える（試験の最初に1回だけ呼ぶ）
function mockStep(on: Parameters<TestBody>[1]) {
  const box: { sent: unknown } = { sent: 'not-sent' }
  on('turn.step', async function* ($, e) {
    box.sent = e.effort
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [] } as never
  })
  // 返答を作る直前の呼び出しを1回流し、モデルに届いた強さを返す
  return async (
    $: Parameters<TestBody>[0],
    input: { effort?: 'low' | 'medium' | 'high' | 'xhigh' | 'max'; agentId?: string },
  ): Promise<unknown> => {
    box.sent = 'not-sent'
    const s = $.turn.step({ turnId: 't', index: 0, model: 'opus', messageCount: 1, ...input } as never)
    for await (const _ of s) {
      // 送った中身は見ない
    }
    await s.result
    return box.sent
  }
}

test('考える強さ：押した強さで返答を作り、同じボタンをもう一度押すと /effort の強さに戻る', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  const step = mockStep(on)
  const ui = await $.ui.mount({ plugin: 'senmu-panel', component: 'AbovePrompt', surface: 'terminal', props: { hasSurvey: false } as never })
  expect((await ui.find({ key: 'effort-medium' }))?.text).toBe('中')
  expect((await ui.find({ key: 'effort-high' }))?.text).toBe('高')
  expect((await ui.find({ key: 'effort-xhigh' }))?.text).toBe('超高')
  // 押す前は /effort の強さのまま
  expect(await step($, { effort: 'high' })).toBe('high')
  // 〔超高〕を押すと、次の返答から超高で作り、続ける
  await ui.press({ key: 'effort-xhigh' })
  expect(await step($, { effort: 'high' })).toBe('xhigh')
  expect(await step($, { effort: 'high' })).toBe('xhigh')
  // 〔中〕に変えると中
  await ui.press({ key: 'effort-medium' })
  expect(await step($, { effort: 'high' })).toBe('medium')
  // 部下に任せた作業（サブエージェント）と、強さの設定が無いモデルは触らない
  expect(await step($, { effort: 'low', agentId: 'a1' })).toBe('low')
  expect(await step($, {})).toBe(undefined)
  // 選んでいる〔中〕をもう一度押すと選択を外し、/effort の強さに戻る
  await ui.press({ key: 'effort-medium' })
  expect(await step($, { effort: 'high' })).toBe('high')
  await ui.unmount()
})

test('考える強さ：前の会話で選んだ強さを、次の会話でも続ける', async ($, on) => {
  mock.clock(on)
  // 前の会話で〔高〕を選んで残った状態
  mock.store(on, { effortPick: 'high' })
  mockPull(on)
  const step = mockStep(on)
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  expect(await step($, { effort: 'xhigh' })).toBe('high')
})

// ★2026-11-03 専務承認（案1）：控え帳の各行の〔消す〕は2回押しで消える。1回目では消えない
test('控え帳の〔消す〕は2回押すとその行だけ消える', async ($, on) => {
  mock.clock(on)
  mock.store(on)
  on('turn.complete', ($, e) => ({ text: e.answer }))
  on('ui.toast', () => ({ value: undefined }))
  mock.env(on, { HOME: '/h' })
  const files = new Map<string, string>()
  on('fs.exists', ($, e) => ({ value: files.has(key(e.path)) }))
  on('fs.read', ($, e) => ({ value: files.get(key(e.path)) ?? '' }))
  on('fs.write', ($, e) => {
    files.set(key(e.path), e.text)
    return { value: undefined }
  })
  const path = '/h/dotfiles/claude/hikaecho/hikaecho.jsonl'
  const a = { id: 'a1', at: '2026-11-03 08:00', pc: 'p', source: 'senmu', text: '消す行', status: 'open' }
  const b = { id: 'b2', at: '2026-11-03 09:00', pc: 'p', source: 'senmu', text: '残す行', status: 'open' }
  files.set(path, JSON.stringify(a) + '\n' + JSON.stringify(b) + '\n')
  // 返答の終わりに控え帳を読み込む
  await $.turn.complete({ answer: '承知しました。', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' })
  const pane = await $.ui.mount({ ...PANE, surface: 'terminal', props: {} as never })
  await pane.press({ key: 'tab-notes' })
  // 1回目：〔本当に消す〕に変わるだけで、ファイルは変わらない
  await pane.press({ key: 'n-del-a1' })
  expect((await pane.find({ key: 'n-del-a1' }))?.text).toBe('本当に消す')
  expect(files.get(path)?.includes('消す行')).toBe(true)
  // 2回目：その行だけ消え、ほかの行は残る
  await pane.press({ key: 'n-del-a1' })
  expect(files.get(path)?.includes('"a1"')).toBe(false)
  expect(files.get(path)?.includes('残す行')).toBe(true)
  expect((await pane.find({ key: 'tab-notes' }))?.text).toBe('控え帳 1')
  await pane.unmount()
})

// 毎朝8:10の原料在庫の確かめ（2026-11-12 専務指示「毎朝8:10にしてくれ」）
//   asks＝操作盤が会話に送った依頼の文
function mockGenryo(on: Parameters<TestBody>[1]) {
  mockPull(on, { env: { COMPUTERNAME: 'MINO_SENMU' } })
  const asks: string[] = []
  on('prompt.submit', ($, e) => {
    if (e.text.startsWith('【原料在庫の朝の確かめ')) asks.push(e.text)
    return { text: e.text, context: e.context }
  })
  return asks
}
const at = (h: number, m: number, day = 12) => new Date(2026, 10, day, h, m, 0, 0).getTime()

test('8:10より前に開いた会話では、8:10になったら1回だけ頼み、翌朝8:10にまた頼む', async ($, on) => {
  const clock = mock.clock(on, { now: at(7, 0) })
  mock.store(on)
  const asks = mockGenryo(on)
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(asks.length).toBe(0)
  await clock.set(at(8, 9))
  expect(asks.length).toBe(0)
  await clock.set(at(8, 10))
  await clock.advance(20000)                                           // 引き受けを決める待ち（3秒＋0〜10秒＋1.5秒）
  expect(asks.length).toBe(1)
  await clock.set(at(23, 0))
  expect(asks.length).toBe(1)
  await clock.set(at(8, 10, 13))
  await clock.advance(20000)
  expect(asks.length).toBe(2)
})

test('8:10を過ぎて開いた会話では開いたときに1回頼み、同じ日に開き直しても頼まない', async ($, on) => {
  const clock = mock.clock(on, { now: at(9, 0) })
  mock.store(on)
  const asks = mockGenryo(on)
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  await clock.advance(20000)                                           // 会話の始まりのあと、引き受けを決める待ち（3秒＋0〜10秒＋1.5秒）
  expect(asks.length).toBe(1)
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  await clock.advance(20000)
  expect(asks.length).toBe(1)
})

test('自動の実行（claude -p）では頼まない', async ($, on) => {
  const clock = mock.clock(on, { now: at(9, 0) })
  mock.store(on)
  mockPull(on, { env: { COMPUTERNAME: 'MINO_SENMU', CLAUDE_CODE_ENTRYPOINT: 'sdk-cli' } })
  const asks: string[] = []
  on('prompt.submit', ($, e) => {
    asks.push(e.text)
    return { text: e.text, context: e.context }
  })
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  await clock.set(at(8, 10, 13))
  expect(asks.length).toBe(0)
})

// その日の最初の起動のときのメールの確認（2026-12-24 専務「8：00ではなくその日の起動時」）
function mockMail(on: Parameters<TestBody>[1], env: Record<string, string>) {
  mockPull(on, { env })
  const asks: string[] = []
  on('prompt.submit', ($, e) => {
    if (e.text.startsWith('【朝のメールの確認】')) asks.push(e.text)
    return { text: e.text, context: e.context }
  })
  return asks
}

test('メールの確認は、その日の最初の起動で1回だけ頼み、翌日の起動でまた頼む', async ($, on) => {
  const clock = mock.clock(on, { now: at(7, 0) })
  mock.store(on)
  const asks = mockMail(on, { COMPUTERNAME: 'MINO_SENMU' })
  const open = async () => {
    await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
    await clock.advance(20000)
  }
  await open()
  expect(asks.length).toBe(1)
  await open()
  expect(asks.length).toBe(1)
  await clock.set(at(7, 0, 13))
  await clock.advance(20000)
  expect(asks.length).toBe(1) // 日をまたいだだけでは頼まない
  await open()
  expect(asks.length).toBe(2)
})

test('メールの確認は、専務PCのほか・自動の実行では頼まない', async ($, on) => {
  const clock = mock.clock(on, { now: at(7, 0) })
  mock.store(on)
  const env: Record<string, string> = {}
  const asks = mockMail(on, env)
  const open = async () => {
    await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
    await clock.advance(20000)
  }
  await open() // Linux（COMPUTERNAME が無い）
  expect(asks.length).toBe(0)
  env.COMPUTERNAME = 'MINO_SENMU'
  env.CLAUDE_CODE_ENTRYPOINT = 'sdk-cli'
  await open()
  expect(asks.length).toBe(0)
})

// 定期の知らせや報告は、非アクティブなセッションが引き受ける（2026-12-10 専務「直せ」）
//   other＝ほかのセッションの記録（lastPrompt＝専務が最後に打ち込んだ時刻）
function mockSessions(on: Parameters<TestBody>[1], other: { lastPrompt: number; status: string; alive: number }) {
  // セッションの記録のフォルダは、入れ物の中のファイルを返す
  const { files } = mockPull(on, {
    env: { COMPUTERNAME: 'MINO_SENMU' },
    list: (dir, fs) =>
      dir.endsWith('/senmu-sessions')
        ? [...fs.keys()]
            .filter(k => k.startsWith(dir + '/'))
            .map(k => ({ name: k.slice(dir.length + 1), kind: 'file', size: 0, mtimeMs: 0 }))
        : undefined,
  })
  files.set('/h/.claude/state/senmu-sessions/other.json', JSON.stringify({ id: 'other', ...other }) + '\n')
  const asks: string[] = []
  on('prompt.submit', ($, e) => {
    if (e.text.startsWith('【原料在庫の朝の確かめ')) asks.push(e.text)
    return { text: e.text, context: e.context }
  })
  return { asks, files }
}

test('定期の報告：ほかのセッションがアクティブなら、このセッション（非アクティブ）がすぐ引き受ける', async ($, on) => {
  const clock = mock.clock(on, { now: at(7, 0) })
  mock.store(on)
  const { asks } = mockSessions(on, { lastPrompt: at(7, 55), status: 'idle', alive: at(8, 10) + 2000 })
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  await clock.set(at(8, 10))
  await clock.advance(20000)
  expect(asks.length).toBe(1)
})

test('定期の報告：このセッションがアクティブなら引き受けず、ほかが1分引き受けなければ代わりに引き受ける', async ($, on) => {
  const clock = mock.clock(on, { now: at(7, 0) })
  mock.store(on)
  const { asks } = mockSessions(on, { lastPrompt: at(7, 0), status: 'idle', alive: at(8, 10) + 2000 })
  await $.session.start({ cwd: '/h/mino-sakura-hq', surface: 'desktop', isInteractive: true })
  // 専務がこのセッションで打ち込む（このセッションがアクティブになる）
  await clock.set(at(8, 5))
  await $.prompt.submit({ text: '在庫を見せて' } as never)
  await clock.set(at(8, 10))
  await clock.advance(20000)
  expect(asks.length).toBe(0)                                          // 非アクティブなほかのセッションに任せて待つ
  await clock.advance(70000)
  expect(asks.length).toBe(1)                                          // ほかが引き受けなかったので代わりに引き受ける
})
