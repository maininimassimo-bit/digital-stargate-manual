"use strict";
const {spawn} = require("node:child_process");
const [fixture, directory, nonce] = process.argv.slice(2);
const child = spawn(process.execPath,[fixture,"parent",directory,nonce],
    {stdio:["pipe","pipe","inherit"],windowsHide:true});
child.stdout.pipe(process.stdout);
process.stdin.pipe(child.stdin);
child.on("close",code=>{process.exitCode=code??1;process.stdin.destroy();});
