import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';
import * as durable from '../../src/lib/probes/durable-read-model.ts';

function load(file, modules = {}, globals = {}) {
  const exports = {};
  vm.runInNewContext(ts.transpileModule(fs.readFileSync(file, 'utf8'), { compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX,
  } }).outputText, { exports, require: name => { assert.ok(Object.hasOwn(modules, name), name); return modules[name]; },
    AbortController, ...globals });
  return exports;
}
const data = load('scripts/browser-fixtures/paper-v6-archive-data.ts');
const protocol = load('src/lib/probes/paper-v6-archive-api.ts', { './durable-read-model': durable }, { TextEncoder });
const deferred = () => { let resolve; const promise = new Promise(r => { resolve = r; }); return { promise, resolve }; };
const owner = data.ARCHIVE_ALICE, bob = data.ARCHIVE_BOB, oldRun = data.ARCHIVE_OLD_RUN, newRun = data.ARCHIVE_NEW_RUN;

function harness(options = {}) {
  const hooks = [], effects = [], calls = [];
  let index = 0, rendering = false, dirty = false, tree, activeOwner = owner, mountedOwner = owner, disposed = false;
  const same = (a, b) => a && b && a.length === b.length && a.every((value, i) => Object.is(value, b[i]));
  const memo = (fn, deps) => { const slot = index++; if (!hooks[slot] || !same(hooks[slot].deps, deps)) hooks[slot] = { deps, value: fn() }; return hooks[slot].value; };
  const effect = layout => (fn, deps) => {
    const slot = index++;
    if (!hooks[slot] || !same(hooks[slot].deps, deps)) {
      const entry = { deps, cleanup: hooks[slot]?.cleanup }; hooks[slot] = entry;
      effects.push({ layout, run() { entry.cleanup?.(); entry.cleanup = fn(); } });
    }
  };
  const react = { useMemo: memo, useCallback: (fn, deps) => memo(() => fn, deps),
    useEffect: effect(false), useLayoutEffect: effect(true),
    useRef: value => memo(() => new Proxy({ current: value }, {
      get(target, key) { if (key === 'current') assert.equal(rendering, false, 'no render-time ref reads'); return Reflect.get(target, key); },
      set(target, key, value) { if (key === 'current') assert.equal(rendering, false, 'no render-time ref writes'); return Reflect.set(target, key, value); },
    }), []),
    useState(value) { const slot = index++; hooks[slot] ??= { value: typeof value === 'function' ? value() : value }; const cell = hooks[slot];
      return [cell.value, next => { if (disposed || hooks[slot] !== cell) return;
        const result = typeof next === 'function' ? next(cell.value) : next;
        if (!Object.is(result, cell.value)) { cell.value = result; dirty = true; }
      }]; },
  };
  const api = {
    async directory(after, through, signal) {
      const request = { kind: 'directory', after, through, signal, owner: activeOwner }; calls.push(request);
      if (options.directory) return options.directory(request);
      const raw = data.archiveDirectoryFixture(activeOwner);
      return protocol.parsePaperV6Directory(raw, request.owner, after, through);
    },
    async summary(run, signal) {
      const request = { kind: 'summary', run, signal, owner: activeOwner }; calls.push(request);
      const raw = data.archiveSummaryFixture(request.owner, run);
      if (options.summaryGate?.run === run) await options.summaryGate.gate.promise;
      if (options.summary) return options.summary(request);
      return protocol.parsePaperV6Summary(raw, request.owner, run);
    },
    async history(run, pin, after, signal) {
      const request = { kind: 'history', run, pin, after, signal, owner: activeOwner }; calls.push(request);
      const raw = data.archiveHistoryFixture(request.owner, run, after, options.pageSize ?? 25);
      if (options.history) return options.history(request, raw);
      return protocol.parsePaperV6ArchiveHistory(raw, request.owner, run, pin, after);
    },
  };
  const jsx = (type, props, key) => ({ type, props, key });
  const { PaperV6Archive: Outer, PaperV6ArchiveSession: Session } = load('src/components/probes/PaperV6Archive.tsx', {
    react, 'react/jsx-runtime': { jsx, jsxs: jsx }, '@/lib/probes/durable-read-model': durable,
    '@/lib/probes/paper-v6-archive-api': protocol,
  }, { process: { env: {} } });
  let props = { owner, token: 'synthetic-A', apiOverride: api };
  function passive() { let i; while ((i = effects.findIndex(entry => !entry.layout)) >= 0) effects.splice(i, 1)[0].run(); }
  function render(runPassive = true) {
    if (mountedOwner !== props.owner) {
      for (const hook of hooks) hook.cleanup?.(); hooks.length = 0; effects.length = 0; mountedOwner = props.owner;
    }
    assert.equal(Outer(props).key, props.owner);
    index = 0; dirty = false; rendering = true; try { tree = Session(props); } finally { rendering = false; }
    let i; while ((i = effects.findIndex(entry => entry.layout)) >= 0) effects.splice(i, 1)[0].run();
    if (runPassive) passive();
  }
  const nodes = node => {
    if (!node || typeof node !== 'object') return [];
    if (typeof node.type === 'function') return nodes(node.type(node.props));
    return [node, ...[node.props?.children].flat(Infinity).flatMap(nodes)];
  };
  const text = node => nodes(node).flatMap(item => [item.props?.children].flat(Infinity).filter(value => typeof value === 'string' || typeof value === 'number')).join(' ').replace(/\s+/g, ' ').trim();
  const button = label => { const found = nodes(tree).find(item => item.type === 'button' && text(item) === label); assert.ok(found, label); return found; };
  render();
  return { calls,
    async flush(runPassive = true) { for (let i = 0; i < 8; i++) { await new Promise(setImmediate); if (dirty) render(runPassive); } },
    text: () => text(tree),
    select(run, runPassive = true) { nodes(tree).find(item => item.type === 'select').props.onChange({ target: { value: run } }); if (dirty) render(runPassive); },
    click(label) { const item = button(label); assert.equal(!!item.props.disabled, false, label); item.props.onClick(); if (dirty) render(); },
    doubleClick(label) { const item = button(label); item.props.onClick(); item.props.onClick(); if (dirty) render(); },
    disabled: label => !!button(label).props.disabled,
    changeToken(runPassive = true) { props = { ...props, token: props.token + '-refreshed' }; render(runPassive); },
    changeOwner() { activeOwner = bob; props = { ...props, owner: bob, token: 'synthetic-B' }; render(); },
    relogin() { for (const hook of hooks) hook.cleanup?.(); hooks.length = 0; effects.length = 0;
      props = { ...props, token: props.token + '-new-session' }; render(); },
    passive,
    dispose() { for (const hook of hooks) hook.cleanup?.(); effects.length = 0; disposed = true; },
  };
}

test('saved balances, held positions, ancestry and trade evidence load with no worker API', async () => {
  const h = harness(); await h.flush();
  assert.match(h.text(), /ALICE-PRIVATE-1/); assert.match(h.text(), /exact 75\.00000000000000001277675 USD/);
  assert.match(h.text(), /0\.248630666603680231/); assert.match(h.text(), /eligible for selection/);
  assert.match(h.text(), /Original SHA-256/); assert.match(h.text(), /generation 1/);
  assert.match(h.text(), /Closing state at read time: applied/); assert.match(h.text(), /separate from the projection at the cutoff/);
  assert.equal(h.calls.filter(item => item.kind === 'summary').length, 1);
  assert.ok(h.calls.every(item => ['directory', 'summary', 'history'].includes(item.kind)));
  h.dispose(); assert.ok(h.calls.every(item => item.signal.aborted));
});

test('a held old-run response cannot publish after archived-run selection, including before passive cleanup', async () => {
  const gate = deferred(); const h = harness({ summaryGate: { run: oldRun, gate } }); await h.flush();
  h.select(newRun, false); gate.resolve(); await h.flush(false);
  assert.doesNotMatch(h.text(), /Archived run 33333333-3333-4333-8333-333333333331 ·/);
  assert.equal(h.calls.filter(item => item.kind === 'history' && item.run === oldRun).length, 0);
  h.passive(); await h.flush(); assert.match(h.text(), new RegExp(`Archived run ${newRun}`));
  assert.ok(h.calls.find(item => item.kind === 'summary' && item.run === oldRun).signal.aborted); h.dispose();
});

test('token refresh masks the old private view immediately and rejects a delayed old history', async () => {
  const gate = deferred(); let held = false;
  const h = harness({ history: async (request, raw) => {
    if (!held) { held = true; await gate.promise; }
    return protocol.parsePaperV6ArchiveHistory(raw, request.owner, request.run, request.pin, request.after);
  } });
  await h.flush(); assert.match(h.text(), /ALICE-PRIVATE-1/);
  h.changeToken(false); assert.doesNotMatch(h.text(), /ALICE-PRIVATE/);
  gate.resolve(); await h.flush(false); assert.doesNotMatch(h.text(), /ALICE-PRIVATE/);
  h.passive(); await h.flush(); assert.match(h.text(), /ALICE-PRIVATE-1/);
  assert.ok(h.calls.filter(item => item.kind === 'history')[0].signal.aborted); h.dispose();
});

test('account replacement drops selection and rejects the previous account history on late completion', async () => {
  const gate = deferred();
  const h = harness({ history: async (request, raw) => {
    if (request.owner === owner) await gate.promise;
    return protocol.parsePaperV6ArchiveHistory(raw, request.owner, request.run, request.pin, request.after);
  } });
  await h.flush(); h.changeOwner(); await h.flush();
  assert.match(h.text(), /BOB-PRIVATE-1/); assert.match(h.text(), new RegExp(data.ARCHIVE_BOB_RUN));
  assert.doesNotMatch(h.text(), /ALICE-PRIVATE/); gate.resolve(); await h.flush();
  assert.match(h.text(), /BOB-PRIVATE-1/); assert.doesNotMatch(h.text(), /ALICE-PRIVATE/);
  assert.ok(h.calls.filter(item => item.owner === owner).every(item => item.signal.aborted)); h.dispose();
});

test('byte-shortened history pages use returned cursors, retain cutoff, and lock duplicate clicks', async () => {
  const h = harness({ pageSize: 1 }); await h.flush();
  assert.match(h.text(), /through 1\s*, of cutoff 3/); h.doubleClick('Next transitions'); await h.flush();
  assert.match(h.text(), /Transitions after 1 through 2/);
  assert.equal(h.calls.filter(item => item.kind === 'history' && item.after === '1').length, 1);
  h.click('Next transitions'); await h.flush(); assert.equal(h.disabled('Next transitions'), true);
  assert.ok(h.calls.filter(item => item.kind === 'history').every(item => item.pin.sequence === '3' && item.pin.sha256 === data.archiveHash(3)));
  h.click('First transitions'); await h.flush(); assert.match(h.text(), /Transitions after 0 through 1/); h.dispose();
});

test('an unavailable next page retains the verified page and a refresh can recover', async () => {
  const h = harness({ pageSize: 1, history: async (request, raw) => {
    if (request.after === '1') throw Error('private-server-detail');
    return protocol.parsePaperV6ArchiveHistory(raw, request.owner, request.run, request.pin, request.after);
  } });
  await h.flush(); h.click('Next transitions'); await h.flush();
  assert.match(h.text(), /verified page and its cutoff are retained/); assert.match(h.text(), /Transitions after 0 through 1/);
  assert.doesNotMatch(h.text(), /private-server-detail/);
  h.click('Refresh archive'); await h.flush(); assert.doesNotMatch(h.text(), /next archive page is unavailable/); h.dispose();
});

test('a failed summary refresh retains the complete prior page and cutoff while reporting busy accurately', async () => {
  const gate = deferred(); let summaries = 0;
  const h = harness({ pageSize: 1, summary: async request => {
    if (++summaries === 2) { await gate.promise; throw Error('private-refresh-detail'); }
    return protocol.parsePaperV6Summary(data.archiveSummaryFixture(request.owner, request.run), request.owner, request.run);
  } });
  await h.flush(); h.click('Refresh archive'); await h.flush();
  assert.match(h.text(), /Loading the selected archive/);
  assert.match(h.text(), /ALICE-PRIVATE-1/); assert.match(h.text(), /cutoff transition 3/);
  assert.match(h.text(), /Transitions after 0 through 1/); assert.equal(h.disabled('Next transitions'), true);
  gate.resolve(); await h.flush();
  assert.match(h.text(), /previously verified snapshot remains shown at its original cutoff/);
  assert.doesNotMatch(h.text(), /Loading the selected archive|private-refresh-detail/);
  assert.match(h.text(), /Transitions after 0 through 1/); assert.equal(h.disabled('Next transitions'), false);
  assert.equal(h.calls.filter(item => item.kind === 'history').length, 1);
  h.changeToken(false); assert.doesNotMatch(h.text(), /ALICE-PRIVATE/);
  h.passive(); await h.flush(); assert.match(h.text(), /ALICE-PRIVATE-1/); h.dispose();
});

test('a newer summary with failed history never replaces the prior complete snapshot or its pin', async () => {
  const gate = deferred(); let summaries = 0, histories = 0;
  const h = harness({ pageSize: 1, summary: async request => {
    const raw = data.archiveSummaryFixture(request.owner, request.run);
    if (++summaries === 2) {
      raw.through_sequence = '4'; raw.through_sha256 = data.archiveHash(4);
      raw.record.sequence = '4'; raw.record.entry_sha256 = data.archiveHash(4); raw.record.previous_sha256 = data.archiveHash(3);
      raw.projection.reserve = '999';
    }
    return protocol.parsePaperV6Summary(raw, request.owner, request.run);
  }, history: async (request, raw) => {
    if (++histories === 2) { await gate.promise; throw Error('private-new-history-detail'); }
    return protocol.parsePaperV6ArchiveHistory(raw, request.owner, request.run, request.pin, request.after);
  } });
  await h.flush(); h.click('Refresh archive'); await h.flush();
  assert.match(h.text(), /Loading the selected archive/); assert.match(h.text(), /cutoff transition 3/);
  assert.doesNotMatch(h.text(), /exact 999 USD|cutoff transition 4/);
  gate.resolve(); await h.flush();
  assert.match(h.text(), /cutoff transition 3/); assert.match(h.text(), /Transitions after 0 through 1/);
  assert.doesNotMatch(h.text(), /Loading the selected archive|exact 999 USD|cutoff transition 4|private-new-history-detail/);
  h.click('Next transitions'); await h.flush();
  assert.equal(h.calls.filter(item => item.kind === 'history').at(-1).pin.sequence, '3');
  assert.equal(h.calls.filter(item => item.kind === 'history').at(-1).pin.sha256, data.archiveHash(3));
  assert.match(h.text(), /Transitions after 1 through 2/); h.dispose();
});

test('refresh replaces the complete view only after matching new summary and history both verify', async () => {
  const gate = deferred(); let summaries = 0, histories = 0;
  const h = harness({ pageSize: 1, summary: async request => {
    const raw = data.archiveSummaryFixture(request.owner, request.run);
    if (++summaries === 2) {
      raw.through_sequence = '4'; raw.through_sha256 = data.archiveHash(4); raw.projection.reserve = '999';
      raw.record.sequence = '4'; raw.record.entry_sha256 = data.archiveHash(4); raw.record.previous_sha256 = data.archiveHash(3);
    }
    return protocol.parsePaperV6Summary(raw, request.owner, request.run);
  }, history: async (request, raw) => {
    if (++histories === 2) { await gate.promise; raw.through_sequence = '4'; raw.through_sha256 = data.archiveHash(4); }
    return protocol.parsePaperV6ArchiveHistory(raw, request.owner, request.run, request.pin, request.after);
  } });
  await h.flush(); h.click('Refresh archive'); await h.flush();
  assert.match(h.text(), /cutoff transition 3/); assert.doesNotMatch(h.text(), /exact 999 USD/);
  gate.resolve(); await h.flush();
  assert.match(h.text(), /cutoff transition 4/); assert.match(h.text(), /exact 999 USD/);
  assert.match(h.text(), /through 1\s*, of cutoff 4/); assert.doesNotMatch(h.text(), /Loading the selected archive/); h.dispose();
});

test('unmount aborts a pending history and no later follow-on request is dispatched', async () => {
  const gate = deferred(); const h = harness({ summaryGate: { run: oldRun, gate } }); await h.flush();
  h.dispose(); gate.resolve(); await h.flush();
  assert.ok(h.calls.every(item => item.signal.aborted)); assert.equal(h.calls.filter(item => item.kind === 'history').length, 0);
});

test('same-account logout and re-login do not admit a late reply from the earlier mount', async () => {
  const gate = deferred(); let first = true;
  const h = harness({ history: async (request, raw) => {
    if (first) { first = false; await gate.promise; raw.records[0].data.birth_members[0].name = 'STALE-LOGIN-PRIVATE'; }
    return protocol.parsePaperV6ArchiveHistory(raw, request.owner, request.run, request.pin, request.after);
  } });
  await h.flush(); h.relogin(); await h.flush(); gate.resolve(); await h.flush();
  assert.match(h.text(), /ALICE-PRIVATE-1/); assert.doesNotMatch(h.text(), /STALE-LOGIN-PRIVATE/); h.dispose();
});

test('directory paging follows its own cutoff while retaining an independently selected run', async () => {
  const h = harness({ directory: async request => {
    const raw = data.archiveDirectoryFixture();
    if (request.after === null) { raw.records.pop(); raw.next_run_id = oldRun; raw.has_more = true; }
    else raw.records.shift();
    return protocol.parsePaperV6Directory(raw, request.owner, request.after, request.through);
  } });
  await h.flush(); h.doubleClick('Next saved runs'); await h.flush();
  assert.equal(h.calls.filter(item => item.kind === 'directory').length, 2);
  assert.equal(h.calls.at(-1).after, oldRun); assert.equal(h.calls.at(-1).through, newRun);
  assert.match(h.text(), new RegExp(`Archived run ${oldRun}`));
  assert.equal(h.calls.filter(item => item.kind === 'summary').length, 1); h.dispose();
});

test('probes page renders archive and controls as independent siblings for the authenticated v6 owner', () => {
  const calls = [], jsx = (type, props, key) => ({ type, props, key });
  const source = ts.createSourceFile('page.tsx', fs.readFileSync('src/app/(dashboard)/probes/page.tsx', 'utf8'), ts.ScriptTarget.Latest);
  const modules = {};
  for (const declaration of source.statements.filter(ts.isImportDeclaration)) {
    const name = declaration.moduleSpecifier.text; modules[name] = {};
    for (const binding of declaration.importClause?.namedBindings?.elements ?? []) modules[name][binding.name.text] = binding.name.text;
  }
  Object.assign(modules, { react: {}, 'react/jsx-runtime': { jsx, jsxs: jsx },
    '@/components/auth/AuthProvider': { useAuth: () => ({ user: { id: owner }, session: { access_token: 'synthetic-owner-token' }, loading: false }) } });
  const page = load('src/app/(dashboard)/probes/page.tsx', modules, { process: { env: { NEXT_PUBLIC_VN_SERVICE_MODE: 'paper-v6' } } });
  const tree = page.default(); calls.push(...tree.props.children);
  assert.deepEqual(calls.map(item => item.type), ['PaperV6Dashboard', 'PaperV6Archive']);
  assert.ok(calls.every(item => item.props.owner === owner && item.props.token === 'synthetic-owner-token'));
});
