'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { spawn } = require('node:child_process');

const python = 'C:/Program Files/DSG-MARS-v12-Signer/python/python.exe';
const coordinator = 'K:/DigitalStarGate/pixinsight-coordination-20261114-r1';
const controller = 'O:/dsg-shared-runtime-v3/calibration-pair-operation-design-20261115-r3/controller';
const candidate = 'O:/BKL046-API-probe-R4-Candidata-Python-20261207/candidata';
const roleFile = candidate + '/probe_common_owner_r3.cjs';
const parentFile = candidate + '/project/tools/scientific_transients/probe_parent_run.py';
const descriptor = candidate + '/candidate-descriptor-8cafd774c62849b2f9c3193f1f82c98b.json';
const sha = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const bytes = (filename, pin) => {
  const raw = fs.readFileSync(filename);
  assert.equal(sha(raw), pin, filename);
  return raw;
};
const packageData = JSON.parse(bytes(descriptor, 'a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'));
const candidatePin = filename => {
  const prefix = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-candidata-python-r17-20261207/';
  const logical = prefix + filename.slice(candidate.length + 1);
  const row = packageData.rows.find(row => row.path === logical);
  assert(row, logical);
  return row.sha256;
};
bytes(parentFile, candidatePin(parentFile));
assert.equal(packageData.invocation.executable, python);
bytes(python, 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d');

const staticFiles = new Map([
  [controller + '/coordinator-binding.cjs', bytes(controller + '/coordinator-binding.cjs',
    'd98d655ee940f163a03e45b417eff6449da60da7cc58027d41f3add8832a5d56')],
  [controller + '/coordinator-trust.json', bytes(controller + '/coordinator-trust.json',
    '51feff3531e399660d1e4233a7f08a82419e007d0b1b3aad53654d0d602f4e5e')],
]);
for (const row of JSON.parse(staticFiles.get(controller + '/coordinator-trust.json')).rows) {
  assert(row.path.startsWith(coordinator + '/') && !row.path.includes('/state/'));
  staticFiles.set(row.path, bytes(row.path, row.sha256));
}
const guardFile = coordinator + '/coordinator.py';
const guardPin = sha(staticFiles.get(guardFile));
const exported = { exports: {} };
vm.runInThisContext('(function(module,require){' + bytes(roleFile, candidatePin(roleFile)).toString('utf8') + '\n})')
  (exported, name => { assert.equal(name, 'node:vm'); return require(name); });
const { OwnedCommonAdmission } = exported.exports;

const isolatedGuardian = [
  'from pathlib import Path',
  'import hashlib, sys',
  'source = Path(sys.argv[1])',
  'raw = source.read_bytes()',
  'assert hashlib.sha256(raw).hexdigest() == sys.argv[2]',
  'scope = {"__name__":"witness_only"}',
  'exec(compile(raw,str(source),"exec"),scope)',
  'state = Path(sys.argv[3]).resolve()',
  'assert state.name.startswith("state-") and state.parent.name.startswith("DSG-custody-")',
  'raise SystemExit(scope["serve"]("BKL-051",sys.argv[4],state))',
].join('\n');
const isolatedParent = [
  'import ast, hashlib, sys',
  'from pathlib import Path',
  'source = Path(sys.argv[1])',
  'raw = source.read_bytes()',
  'assert hashlib.sha256(raw).hexdigest() == sys.argv[2]',
  'matches=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=="publish_launch_identity"]',
  'assert len(matches) == 1',
  'scope={}',
  'exec(compile(ast.Module(body=matches,type_ignores=[]),str(source),"exec"),scope)',
  'scope["publish_launch_identity"]()',
  'assert sys.stdin.buffer.read() == b""',
  'raise SystemExit(int(sys.argv[3]))',
].join('\n');

async function bounded(promise, seconds = 55) {
  let timer;
  try {
    return await Promise.race([promise, new Promise((_, reject) => {
      timer = setTimeout(() => reject(Error('Fixture deadline')), seconds * 1000);
    })]);
  } finally { clearTimeout(timer); }
}

async function test(scratch, exitCode) {
  const state = path.join(scratch, 'state-' + exitCode);
  const children = [];
  let activeReads = 0;
  let receiptReads = 0;
  const launch = (code, arguments_, options) => {
    const child = spawn(python, ['-I', '-S', '-B', '-c', code, ...arguments_], options);
    const record = { child, stderr: [], close: new Promise(resolve => child.once('close', resolve)) };
    child.stderr.on('data', chunk => record.stderr.push(chunk.toString()));
    children.push(record);
    return child;
  };
  const host = {
    fs: {readFileSync(filename) {
      if (staticFiles.has(filename)) return staticFiles.get(filename);
      if (filename === coordinator + '/state/active.json') {
        activeReads++;
        return fs.readFileSync(path.join(state, 'active.json'));
      }
      const match = new RegExp('^' + coordinator.replace(/[.]/g, '\\.') + '/state/([a-f0-9-]+-released[.]json)$').exec(filename);
      assert(match, 'Unlisted file in fixture');
      receiptReads++;
      return fs.readFileSync(path.join(state, match[1]));
    }},
    crypto,
    require(name) {
      assert(['node:path','node:vm'].includes(name));
      return require(name);
    },
    cp: {spawn(executable, args, options) {
      assert.equal(executable, python);
      assert.deepEqual(args.slice(0, 4), ['-I', '-S', '-B', '-c']);
      assert.deepEqual(args.slice(5), [guardFile, guardPin, '--milestone', 'BKL-051',
        '--operation', packageData.scope.operationRef, '--guardian', '--identity-v2']);
      return launch(isolatedGuardian, [guardFile, guardPin, state, packageData.scope.operationRef], options);
    }},
  };

  const custody = new OwnedCommonAdmission(host, packageData.scope.operationRef);
  try {
    const reservation = await bounded(custody.start('DSG_PARENT_IDENTITY_FD3_V2', () => launch(
      isolatedParent, [parentFile, candidatePin(parentFile), String(exitCode)], {
        windowsHide: true, stdio: ['pipe', 'pipe', 'pipe', 'pipe'],
      })));
    assert.equal(reservation.child, children[1].child);
    assert.equal(reservation.identity.callerPid, process.pid);
    assert.equal(reservation.identity.pid, reservation.child.pid);
    const id = custody.coordinationRecord.reservation;
    const originalBytes = fs.readFileSync(path.join(state, id + '-original.json'), 'utf8');
    const record = JSON.parse(originalBytes);
    assert.equal(/\x22creationFiletime\x22:\s*([0-9]+)/.exec(originalBytes)?.[1], reservation.identity.creationFiletime);
    assert.equal(record.pid, reservation.identity.pid);
    assert.equal(record.callerPid, process.pid);
    assert.match(reservation.identity.creationFiletime, /^[1-9][0-9]{16,19}$/);

    const child = reservation.child;
    const transport = {
      child, streams: [child.stdin, child.stdout, child.stderr], pending: null, failed: false,
      custody() { assert.equal(this.child, reservation.child); },
      lastResponse: {
        protocol: 'DSG_CAL_API_PARENT_RESPONSE_V1', scope: { operationRef: packageData.scope.operationRef },
        command: 'exit', parentExit0Eligible: true, scientificAcceptance: false,
        result: { state: 'COMPLETED_FILES_RELEASED', normalParentZeroEligible: true },
      },
    };
    custody.attachTransport(transport);
    child.stdin.end();
    transport.closed = await bounded(custody.parent.closePromise);
    assert.equal(transport.closed.code, exitCode);
    if (exitCode === 0) {
      assert.equal((await bounded(custody.release())).status, 'LEASE_RELEASED');
      assert(!fs.existsSync(path.join(state, 'active.json')));
      assert.equal(JSON.parse(custody.releaseRaw).parentExitCode, 0);
    } else {
      await assert.rejects(() => custody.release(), /ORIGINAL_COMPLETED_TRANSPORT/);
      assert(fs.existsSync(path.join(state, 'active.json')));
      assert(!fs.existsSync(path.join(state, id + '-released.json')));
    }
    assert.equal(activeReads, exitCode === 0 ? 2 : 1);
    assert.equal(receiptReads, exitCode === 0 ? 1 : 0);
    return { exitCode, originalProcessIdentityVerified: true, operationalStateAccesses: 0,
      scratchReleaseVerified: exitCode === 0, scratchRetentionVerified: exitCode !== 0 };
  } catch (error) {
    for (const [index, record] of children.entries()) {
      if (record.stderr.length) console.error(index, record.stderr.join(''));
    }
    throw error;
  } finally {
    for (const { child } of children)
      if (child.exitCode === null && child.signalCode === null) child.stdin.end();
    await bounded(Promise.all(children.map(record => record.close)));
  }
}

async function main() {
  const scratch = fs.mkdtempSync(path.join(__dirname, 'DSG-custody-'));
  const cases = [];
  for (const exit of [0, 37]) cases.push(await test(scratch, exit));
  fs.rmSync(scratch, { recursive: true });
  console.log(JSON.stringify({ cases, coordinatorCodeSha256: guardPin, candidateSha256: sha(bytes(descriptor,
    'a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471')),
    coordinatorProcessScannerUsed: true, parentTerminalFrameFixture: true, pixInsightStarted: false,
    admissionRequestedInCanonicalState: false }, null, 2));
}
main().catch(error => { console.error(error); process.exitCode = 1; });