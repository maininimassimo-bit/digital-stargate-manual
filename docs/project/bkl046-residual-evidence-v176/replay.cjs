"use strict";

const assert = require("node:assert/strict");
const {spawn, execFile} = require("node:child_process");
const {createHash} = require("node:crypto");
const {once} = require("node:events");
const fs = require("node:fs");
const path = require("node:path");
const {promisify} = require("node:util");
const vm = require("node:vm");
const exec = promisify(execFile);
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const [python, folder, bank, operation, scenario] = process.argv.slice(2);
assert(/^isolated-guardian-/.test(path.basename(folder)));
const state = path.join(folder, "state");
const manifest = "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150";
const childCode = "import sys,runpy; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('witness',run_name='__main__')";
const collectCode = "import sys,json; from pathlib import Path; sys.path.insert(0,sys.argv.pop(1)); " +
   "import collect_binding as c; r=json.loads(sys.argv[3]); " +
   "print(json.dumps(c.collect(Path(sys.argv[1]),sys.argv[2],r['ack'],r['guardianPid'],c.coordinator_module().toolhelp)))";
const stub = {exports: {}};
let guardian;
let guardianStopped;
const adapter = fs.readFileSync(path.join(folder, "adapter.cjs"), "utf8");
vm.compileFunction(adapter, ["require", "module"])(name => {
   if (name === "node:path") return path;
   assert.equal(name, "node:child_process");
   return {spawn(exe, args, options) {
      assert(!guardian);
      assert.equal(args[3], path.join(folder, "isolated_entry.py"));
      guardian = spawn(exe, args, options);
      guardianStopped = once(guardian, "close");
      return guardian;
   }};
}, stub);

async function main() {
   let original, exited;
   let stdout = "", stderr = "";
   try {
      const owner = await stub.exports.startOriginal({identityProtocol: "DSG_PARENT_IDENTITY_FD3_V2",
         python, milestone: "BKL-046", operation, start() {
            original = spawn(python, ["-I", "-S", "-B", "-c", childCode, __dirname, bank, folder],
               {windowsHide: true, stdio: ["pipe", "pipe", "pipe", "pipe"]});
            original.stdout.on("data", chunk => { stdout += chunk.toString("utf8"); });
            original.stderr.on("data", chunk => { stderr += chunk.toString("utf8"); });
            exited = once(original, "close");
            return original;
         }});
      assert.equal(owner.child, original);
      await assert.rejects(owner.release(), /ORIGINAL_NOT_INTACT_AND_SUCCESSFULLY_EXITED/);
      const req = {ack: owner.identity, guardianPid: guardian.pid};
      const result = await exec(python, ["-I", "-S", "-B", "-c", collectCode, __dirname,
         state, bank, JSON.stringify(req)], {timeout: 12000, windowsHide: true});
      const context = JSON.parse(result.stdout);
      assert.equal(context.guardianPid, guardian.pid);
      assert.equal(context.operatorPid, process.pid);
      assert.equal(context.operation, operation);
      const raw = name => fs.readFileSync(path.join(state, name));
      const active = raw("active.json");
      const acquired = raw(context.reservation + "-acquired.json");
      const bound = raw(context.reservation + "-original.json");
      assert(acquired.equals(active));
      assert.equal(hash(active), context.activeSha256);
      assert.equal(hash(bound), context.originalSha256);
      const frame = {protocol: "BKL046_DRIZZLE_CENTERING_START_BOUND_PARENT_V1", operation,
         reservation: context.reservation, manifestSha256: manifest, pid: original.pid, callerPid: process.pid,
         creationFiletime: owner.identity.creationFiletime, activeSha256: context.activeSha256,
         originalSha256: context.originalSha256, descriptorSha256: context.descriptorSha256};
      if (scenario === "wrong-operation") frame.operation = operation + "_ALTERED";
      if (scenario === "wrong-descriptor") frame.descriptorSha256 = "0".repeat(64);
      if (scenario === "wrong-pin") frame.originalSha256 = "a".repeat(64);
      assert(!fs.existsSync(path.join(folder, "native-binding.json")));
      original.stdin.end(JSON.stringify(frame) + "\n");
      const [exitCode, signalCode] = await exited;
      assert.equal(signalCode, null);
      const releaseFile = path.join(state, context.reservation + "-released.json");
      if (scenario === "success") {
         assert.equal(exitCode, 0, stderr);
         const rawBinding = fs.readFileSync(path.join(folder, "native-binding.json"));
         assert.deepEqual(JSON.parse(rawBinding), context);
         assert.equal(JSON.parse(stdout).bindingSha256, hash(rawBinding));
         assert.equal((await owner.release()).status, "LEASE_RELEASED");
         assert(!fs.existsSync(path.join(state, "active.json")));
         assert.equal(JSON.parse(fs.readFileSync(releaseFile)).parentExitCode, 0);
      } else {
         assert.equal(exitCode, 3, stderr);
         assert.equal(stderr.trim(), {"wrong-pin":"PARENT_REGISTRY_PIN","wrong-operation":"PARENT_BARRIER_SCOPE_MISMATCH","wrong-descriptor":"PARENT_DESCRIPTOR_PIN"}[scenario]);
         assert(!fs.existsSync(path.join(folder, "native-binding.json")));
         await assert.rejects(owner.release(), /ORIGINAL_NOT_INTACT_AND_SUCCESSFULLY_EXITED/);
         assert(active.equals(raw("active.json")));
         assert(!fs.existsSync(releaseFile));
      }
      assert(acquired.equals(raw(context.reservation + "-acquired.json")));
      assert(bound.equals(raw(context.reservation + "-original.json")));
      console.log(JSON.stringify({bank, scenario, exitCode,
         descriptorBindingVerified: scenario === "success", guardedOriginal: true, collectorAndOriginalAgree: scenario === "success",
         released: scenario === "success", earlyReleaseRejected: true, originalRecordsPreserved: true}));
   } finally {
      if (original && !original.stdin.destroyed) original.stdin.end();
      if (guardian && !guardian.stdin.destroyed) guardian.stdin.end();
      if (guardianStopped) await guardianStopped;
   }
}
main().catch(error => { console.error(error); process.exitCode = 1; });