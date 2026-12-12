'use strict';
const assert = require('node:assert/strict');
const cp = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const sync = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {createRequire} = require('node:module');
const readline = require('node:readline');

const SEED_PIN = 'bd0715ce2bcef834b5e8dcdde8beafe2078c3c77e69f9fffad9d0b8d4bb5764b';
const PROTOCOL = 'DSG_PARENT_IDENTITY_FD3_V2';
const OPERATION = '9b1e54b83fc84f75b61d58d1d2c5bd89';
const SCOPE = {operationRef: OPERATION, sessionNonce: '1'.repeat(32),
  planSha256: '2'.repeat(64), implementationSha256: '3'.repeat(64)};

function command(child, sequence, action) {
  child.stdin.write(JSON.stringify({protocol: 'DSG_CAL_API_PARENT_COMMAND_V1',
    scope: SCOPE, sequence, command: action, payload: null}) + '\n');
}

async function response(lines, sequence, action) {
  let timer;
  try {
    const line = await Promise.race([lines.next(), new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error('Timed out waiting for original parent response')), 7000);
    })]);
    assert.equal(line.done, false);
    const reply = JSON.parse(line.value);
    assert.equal(reply.protocol, 'DSG_CAL_API_PARENT_RESPONSE_V1');
    assert.equal(reply.sequence, sequence);
    assert.equal(reply.command, action);
    assert.deepEqual(reply.scope, SCOPE);
    assert.equal(reply.scientificAcceptance, false);
    return reply;
  } finally {clearTimeout(timer);}
}

function parent(python, helper, change, exitCode) {
  const raw = cp.execFileSync(python, ['-I', '-B', '-S', helper, 'stamp', String(process.pid)],
    {encoding: 'utf8', windowsHide: true, timeout: 5000}).trim();
  assert.match(raw, /^\d+$/);
  const stamp = BigInt(raw) + BigInt(change);
  sync.writeSync(3, String(process.pid) + ' ' + stamp + '\n');
  sync.closeSync(3);
  process.stdin.on('end', () => { process.exitCode = Number(exitCode); });
  process.stdin.resume();
}

function load(seedPath) {
  const bytes = sync.readFileSync(seedPath);
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), SEED_PIN);
  const text = bytes.toString('utf8');
  const anchor = "\nconst OP = '1'.repeat(32);";
  const at = text.indexOf(anchor);
  assert(at > 0 && at === text.lastIndexOf(anchor));
  const localRequire = createRequire(seedPath);
  return vm.runInThisContext('(function(require){' + text.slice(0, at) +
    '\nreturn {OwnedCommonAdmission,staticBytes,registry,localRequire};\n})',
    {filename: seedPath + ':pinned-prefix'})(localRequire);
}

async function trial(base, python, helper, scratch, name) {
  const state = path.join(scratch, name);
  await fs.mkdir(state);
  const children = [];
  let guardian, witness, guardError = '', parentError = '';
  function launch(exe, args, identityPipe) {
    const env = {...process.env};
    delete env.DSG_BKL051_UI_CONFIRM;
    const child = cp.spawn(exe, args, {windowsHide: true, env,
      stdio: identityPipe ? ['pipe', 'pipe', 'pipe', 'pipe'] : ['pipe', 'pipe', 'pipe']});
    const closed = new Promise(resolve => child.once('close', (code, signal) => resolve({code, signal})));
    children.push({child, closed});
    return child;
  }
  const active = path.join(state, 'active.json');
  const read = file => {
    if (base.staticBytes.has(file)) return base.staticBytes.get(file);
    const prefix = base.registry + '/state/';
    assert(file.startsWith(prefix), 'read outside authenticated fixture paths');
    const leaf = file.slice(prefix.length);
    assert(leaf === 'active.json' || /^[0-9a-f-]{36}-released\.json$/.test(leaf));
    return sync.readFileSync(path.join(state, leaf));
  };
  const host = {crypto, fs: {readFileSync: read}, cp: {spawn(_exe, args) {
    assert(args.includes('--guardian') && args.includes('--identity-v2'));
    assert.equal(guardian, undefined);
    const executable = name === 'guardianMissing' ? path.join(state, 'missing-guardian.exe') : python;
    guardian = launch(executable, ['-I', '-B', '-S', helper, 'guardian', state, OPERATION], false);
    guardian.stderr?.setEncoding('utf8');
    guardian.stderr?.on('data', chunk => { guardError = (guardError + chunk).slice(-4096); });
    return guardian;
  }}, require: base.localRequire};
  const admission = new base.OwnedCommonAdmission(host, OPERATION);
  const start = () => admission.start(PROTOCOL, () => {
    assert.equal(witness, undefined);
    if (name.startsWith('wire')) {
      witness = launch(python, ['-I', '-B', '-S', helper, 'wire-parent'], true);
    } else {
      const executable = name === 'parentMissing' ? path.join(state, 'missing-parent.exe') : process.execPath;
      witness = launch(executable, [__filename, 'parent', python, helper, name === 'wrongStamp' ? '1' : '0',
        name === 'parentNonzero' ? '37' : '0'], true);
    }
    witness.stderr?.setEncoding('utf8');
    witness.stderr?.on('data', chunk => { parentError = (parentError + chunk).slice(-4096); });
    return witness;
  }, child => assert.strictEqual(child, witness));
  const close = child => children.find(row => row.child === child).closed;
  async function noRelease(bound) {
    const names = await fs.readdir(state);
    assert(names.includes('active.json') && names.some(leaf => leaf.endsWith('-acquired.json')));
    assert.equal(names.some(leaf => leaf.endsWith('-original.json')), bound);
    assert(!names.some(leaf => leaf.endsWith('-released.json')));
  }
  try {
    if (name === 'guardianMissing' || name === 'parentMissing') {
      await assert.rejects(start(), /ORIGINAL_CHILD/);
      const missingGuardian = name === 'guardianMissing';
      const record = missingGuardian ? admission.guardian : admission.parent;
      assert.strictEqual(record.child, missingGuardian ? guardian : witness);
      const result = await close(record.child);
      assert.equal(record.error.code, 'ENOENT');
      assert.strictEqual(admission.firstError, record.captureError);
      assert(admission.secondaryErrors.includes(record.error));
      assert.deepEqual(record.close, result);
      assert.notEqual(result.code, 0);
      assert.equal(admission.failed, true);
      assert.equal(admission.guardianReleaseStarted, false);
      if (missingGuardian) {
        assert.equal(witness, undefined);
        assert.deepEqual(await fs.readdir(state), []);
      } else {
        await noRelease(false);
      }
      return {name, sameFailedChild: true, firstErrorPreserved: true,
        asynchronousSpawnErrorRecorded: true, closeRecorded: true, reservationRetained: !missingGuardian};
    }
    if (name === 'wrongStamp') {
      await assert.rejects(start());
      assert.deepEqual(await close(guardian), {code: 1, signal: null});
      assert.match(guardError, /LAUNCH_HANDLE_IDENTITY_MISMATCH/);
      assert.equal(admission.failed, true);
      assert.equal(admission.releaseAttempted, false);
      assert.strictEqual(admission.parent.child, witness);
      await noRelease(false);
      return {name, alteredWindowsFiletimeRejected: true, reservationRetained: true};
    }
    const result = await start();
    assert.strictEqual(result.child, witness);
    assert.equal(result.identity.pid, witness.pid);
    assert.equal(result.identity.callerPid, process.pid);
    const original = await fs.readFile(path.join(state, admission.coordinationRecord.reservation + '-original.json'), 'utf8');
    assert.equal(/"creationFiletime":\s*(\d+)/.exec(original)[1], result.identity.creationFiletime);
    const transport = {child: witness, streams: [witness.stdin, witness.stdout, witness.stderr],
      pending: null, failed: false, closed: null, custody() {assert.strictEqual(this.child, witness);},
      lastResponse: {protocol: 'DSG_CAL_API_PARENT_RESPONSE_V1', scope: {operationRef: OPERATION},
        command: 'exit', parentExit0Eligible: true, scientificAcceptance: false,
        result: {state: 'COMPLETED_FILES_RELEASED', normalParentZeroEligible: true}}};
    admission.attachTransport(transport);
    if (name.startsWith('wire')) {
      transport.lastResponse = null;
      const output = readline.createInterface({input: witness.stdout, crlfDelay: Infinity});
      try {
        const lines = output[Symbol.asyncIterator]();
        command(witness, 1, 'status');
        const status = await response(lines, 1, 'status');
        assert.equal(status.result.state, 'AWAIT_ORIGINAL_PREPARATION');
        assert.equal(status.parentExit0Eligible, false);
        if (name === 'wireEarlyExit') {
          command(witness, 2, 'exit');
          await assert.rejects(response(lines, 2, 'exit'));
          assert.deepEqual(await close(witness), {code: 73, signal: null});
          assert.match(parentError, /API_PROBE_TRANSPORT_FORMAL_COMPLETION_REQUIRED/);
          await noRelease(true);
          return {name, formalEarlyExitRejected: true, reservationRetained: true};
        }
        command(witness, 2, 'prepare');
        assert.equal((await response(lines, 2, 'prepare')).result.state, 'PREPARED_FIXTURE');
        command(witness, 3, 'release');
        assert.equal((await response(lines, 3, 'release')).parentExit0Eligible, false);
        command(witness, 4, 'exit');
        transport.lastResponse = await response(lines, 4, 'exit');
        assert.equal(transport.lastResponse.parentExit0Eligible, true);
      } finally {output.close();}
    }
    witness.stdin.end();
    transport.closed = await close(witness);
    if (name === 'parentNonzero') {
      assert.deepEqual(transport.closed, {code: 37, signal: null});
      await assert.rejects(admission.release(), /ORIGINAL_COMPLETED_TRANSPORT/);
      assert.equal(admission.guardianReleaseStarted, false);
      await noRelease(true);
      return {name, parentExitObserved: 37, releaseBlocked: true, reservationRetained: true};
    }
    assert.deepEqual(transport.closed, {code: 0, signal: null});
    assert.equal((await admission.release()).status, 'LEASE_RELEASED');
    await assert.rejects(fs.stat(active), {code: 'ENOENT'});
    const receipt = JSON.parse(admission.releaseRaw);
    assert.equal(receipt.parentExitCode, 0);
    return {name, sameNodeChild: true, sameWindowsFiletime: true, realReplicaRelease: true,
      responseFromPinnedParentProtocol: name === 'wireSuccess'};
  } finally {
    for (const {child} of children) if (child.stdin && !child.stdin.destroyed) child.stdin.end();
    let timer;
    try {
      await Promise.race([Promise.all(children.map(row => row.closed)), new Promise((_, reject) => {
        timer = setTimeout(() => reject(new Error('Child did not exit after input closed')), 12000);
      })]);
    } finally {clearTimeout(timer);}
    const expectedGuardClose = ['parentMissing', 'parentNonzero', 'wireEarlyExit'].includes(name)
      && guardError.includes('GUARDIAN_INPUT_LOST_OR_OVERSIZE');
    if (guardError && !expectedGuardClose && !guardError.includes('LAUNCH_HANDLE_IDENTITY_MISMATCH')) {
      process.stderr.write(guardError);
    }
    if (parentError && name !== 'wireEarlyExit') process.stderr.write(parentError);
  }
}

async function main(seed, python, helper, scratch) {
  const base = load(seed);
  const cases = [];
  for (const name of ['success', 'wrongStamp', 'guardianMissing', 'parentMissing', 'parentNonzero',
    'wireSuccess', 'wireEarlyExit']) {
    cases.push(await trial(base, python, helper, scratch, name));
  }
  console.log(JSON.stringify({schema: 'BKL046_API_PROBE_R4_NODE_WINDOWS_REPLICA_V3',
    cases, seedSha256: SEED_PIN, scientificSessionRepresentedByFixture: true,
    historicalClientBinding: 'BKL-051', canonicalAdmission: false, pixInsightStarted: false,
    scientificClosures: 0}, null, 2));
}

const args = process.argv.slice(2);
if (args[0] === 'parent') parent(...args.slice(1));
else main(...args).catch(error => {console.error(error); process.exitCode = 1;});
