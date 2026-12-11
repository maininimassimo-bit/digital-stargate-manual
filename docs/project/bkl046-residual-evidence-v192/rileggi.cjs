"use strict";
const assert = require("node:assert/strict");
const [modulePath, directory, pin, pid, parent, clock] = process.argv.slice(2);
const {loadHandoff} = require(modulePath);
const receipt = loadHandoff({file:require("node:path").join(directory,"handoff.json"), sha256:pin},
    directory,{pid:Number(pid),ppid:Number(parent)},Number(clock));
assert.equal(receipt.scope,"ISOLATED_LAYOUT_ONLY");
assert.equal(receipt.context.binding.helperPid,Number(pid));
