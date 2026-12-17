"use strict";
const {spawn} = require("node:child_process");
const [role, directory, nonce] = process.argv.slice(2);
if (role === "parent") {
    const child = spawn(process.execPath, [__filename, "helper", directory, nonce],
        {stdio:["pipe","pipe","inherit"], windowsHide:true});
    child.stdout.pipe(process.stdout);
    process.stdin.pipe(child.stdin);
    child.on("close", code => { process.exitCode = code ?? 1; process.stdin.destroy(); });
} else if (role === "helper") {
    require("./announce.cjs").announceHelper(directory, nonce);
    process.stdout.write("ready\n");
    process.stdin.resume();
} else {
    throw new Error("unknown test role");
}
