"use strict";
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");
const vm = require("node:vm");

const root = "O:/BKL046-API-probe-R4-Attestazioni-Journal-R18-20261208";
const authorityFile = path.join(root, "autorita.cjs");
const reader = "O:/BKL046-API-probe-R4-Custodia-Journal-R18-20261208/recupera.py";
const codec = "O:/BKL046-API-probe-R4-Launcher-Persistente-R18-20261208/review_authority.cjs";
const python = "C:/Program Files/DSG-MARS-v12-Signer/python/python.exe";
const source = fs.readFileSync(authorityFile);
assert.equal(crypto.createHash("sha256").update(source).digest("hex"),
    "8051e55e18e7a66e7cb4e4c10c9d5ce4f3f5bbdb21c040cd483dee4c41912d3a");
const moduleBox = {exports: {}};
vm.runInThisContext("(function(require,module){"+source.toString("utf8")+"\n})")(require,moduleBox);
const api = moduleBox.exports;
const c = api.primitives(codec);
const raw = value => Buffer.from(c.canonical(value),"utf8");

function sign(role) {
    assert(["STAGE_AUTHORITY", "RETURN_AUTHORITY"].includes(role));
    const pair = crypto.generateKeyPairSync("ed25519");
    const publicSpki = pair.publicKey.export({format:"der",type:"spki"}).toString("base64");
    console.log(JSON.stringify({role, publicSpki}));
    const input = readline.createInterface({input:process.stdin,crlfDelay:Infinity});
    input.once("line", line => {
        input.close();
        const body = JSON.parse(line);
        assert.equal(body.role, role);
        assert.equal(body.protocol, role === "STAGE_AUTHORITY" ? api.STAGE : api.RETURN);
        assert.equal(body.scope, api.SCOPE);
        assert.equal(body.context.operation, "BKL046_R18_RESUME_FIXTURE");
        const packet = raw({body,signature:crypto.sign(null,raw(body),pair.privateKey).toString("base64")});
        console.log(packet.toString("base64"));
    });
}

function recover() {
    const input = JSON.parse(fs.readFileSync(0,"utf8"));
    const pin = Buffer.from(input.policy,"base64");
    const verify = api.createVerifier(codec,pin,input.policySha256,input.expected);
    const outcome = api.recover(verify,Buffer.from(input.stage,"base64"),
        input.receipt === null ? null : Buffer.from(input.receipt,"base64"),
        python,reader,input.journal,input.authority);
    console.log(JSON.stringify(outcome));
}

switch (process.argv[1]) {
case "sign":
    sign(process.argv[2]);
    break;
case "recover":
    recover();
    break;
default:
    throw Error("Unknown fixture role");
}
