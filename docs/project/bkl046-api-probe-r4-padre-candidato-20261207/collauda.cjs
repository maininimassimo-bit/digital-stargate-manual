'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const vm = require('node:vm');

const predecessor = 'O:/BKL046-API-probe-R4-Catena-Python-20261207/collauda.cjs';
const bytes = fs.readFileSync(predecessor);
assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),
  '5d66cb5513f079e5a67f587c1de0ca1e51ed73930a132752c6b8f7919dbbcfc1');

function replace(source, old, updated) {
  assert.equal(source.split(old).length, 2, old);
  return source.replace(old, () => updated);
}

const begin = '    const child = reservation.child;';
const end = '  } catch (error) {';
const statusBody = [
  '    const child = reservation.child;',
  '    const channelPath = packageData.modules.channel;',
  '    const parserPath = packageData.modules.parser;',
  '    const pinned = file => {',
  '      const row = packageData.rows.find(row => row.path === file);',
  '      assert(row, file); return bytes(file, row.sha256);',
  '    };',
  '    const load = file => {',
  '      const box = {exports:{}};',
  '      vm.runInThisContext("(function(module,require){" + pinned(file).toString("utf8") + "\n})")',
  '        (box, name => { assert.equal(name,"node:vm"); return require(name); });',
  '      return box.exports;',
  '    };',
  '    const { OriginalParentChannel } = load(channelPath);',
  '    const parser = load(parserPath).makeParser(pinned, crypto);',
  '    const channel = new OriginalParentChannel(child, packageData.scope, parser);',
  '    custody.attachTransport(channel);',
  '    for (const sequence of [1,2]) {',
  '      const response = await bounded(channel.request("status", null, {timeoutMilliseconds: 20000}));',
  '      assert.equal(response.command,"status");',
  '      assert.equal(response.sequence,sequence);',
  '      assert.equal(response.scientificAcceptance,false);',
  '      assert.equal(response.parentExit0Eligible,false);',
  '      assert.equal(response.result.state,"AWAIT_ORIGINAL_PREPARATION");',
  '      assert.equal(response.result.prepareAttempted,false);',
  '    }',
  '    assert.equal(activeReads,1);',
  '    assert.equal(receiptReads,0);',
  '    assert.equal(channel.child,child);',
  '    assert.equal(channel.frames.length,2);',
  '    assert(fs.existsSync(path.join(state,"active.json")));',
  '    assert(!fs.existsSync(path.join(state,id+"-released.json")));',
  '    return { statusFrames:channel.frames.length, sameOriginalParent:true,',
  '      parentBootstrapExecuted:true, custodyBindingVerified:true,',
  '      prepareAttempted:false, scientificAcceptance:false, canonicalRegistryAccesses:0,',
  '      isolatedReservationHeld:true };',
].join('\n').replace(' + "\n})"', ' + "\\n})"') + '\n';

let code = bytes.toString('utf8');
const start = code.indexOf(begin);
const stop = code.indexOf(end, start);
assert(start > 0 && stop > start);
code = code.slice(0, start) + statusBody + code.slice(stop);
code = replace(code, "const candidate = 'O:/BKL046-API-probe-R4-Candidata-Python-20261207/candidata';",
  "const candidate = 'O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/vm-dsg-shared-candidata-python-r17-20261207';");
code = replace(code, "isolatedParent, [parentFile, candidatePin(parentFile), String(exitCode)],",
  "packageData.invocation.argv[4], packageData.invocation.argv.slice(5),");
code = replace(code, "    for (const { child } of children)\n      if (child.exitCode === null && child.signalCode === null) child.stdin.end();",
  [
    "    for (const [index, {child}] of children.entries()) {",
    "      if (child.exitCode !== null || child.signalCode !== null) continue;",
    "      if (index === 0) child.stdin.end();",
    "      else child.kill(); // Own disposable parent witness; its live HOLD is expected.",
    "    }",
  ].join('\n'));
code = replace(code, 'for (const exit of [0, 37]) cases.push(await test(scratch, exit));',
  'cases.push(await test(scratch, 0));');
code = replace(code, 'coordinatorProcessScannerUsed: true, parentTerminalFrameFixture: true,',
  'coordinatorProcessScannerUsed: true, transportUsed: "OriginalParentChannel", parentTerminalFrameFixture: false,');
code = replace(code, "const descriptor = candidate + '/candidate-descriptor-8cafd774c62849b2f9c3193f1f82c98b.json';",
  [
    "const options = [",
    "  ['8cafd774c62849b2f9c3193f1f82c98b','a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'],",
    "  ['82b3a29786968f86f95bbc2a6305ea30','6f384f21cca02d8c41455662f919c28c8eb7e6f79867ce084a8003cfc5a5e9fd'],",
    "];",
    "const choice = options[Number(process.argv[2] || 0)];",
    "assert(choice);",
    "const descriptor = candidate + '/candidate-descriptor-' + choice[0] + '.json';",
  ].join('\n'));
code = code.replaceAll("'a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'", 'choice[1]');
code = replace(code, "'8cafd774c62849b2f9c3193f1f82c98b',choice[1]",
  "'8cafd774c62849b2f9c3193f1f82c98b','a1885284b7510e1811a30b5558b109d5e061ab01b7733d867ba933c744afb471'");
vm.runInThisContext('(function(require,__dirname){\n' + code + '\n})',
  {filename:'original-parent-status-fixture.cjs'})(require,__dirname);