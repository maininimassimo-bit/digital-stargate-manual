"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {spawnSync}=require("node:child_process");
const {openDpapiKey}=require("./custodia-dpapi.cjs");

const PROTECT=String.raw`
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Add-Type -AssemblyName System.Security
$raw=[Convert]::FromBase64String([Console]::In.ReadToEnd())
try {
    $sealed=[Security.Cryptography.ProtectedData]::Protect($raw,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    [Console]::Out.Write([Convert]::ToBase64String($sealed))
} finally {
    [Array]::Clear($raw,0,$raw.Length)
}
`;

function seal(raw){
    const input=Buffer.from(raw.toString("base64"),"ascii");
    try {
        const exe=path.join(process.env.SystemRoot,"System32","WindowsPowerShell","v1.0","powershell.exe");
        const result=spawnSync(exe,["-NoProfile","-NonInteractive","-EncodedCommand",
            Buffer.from(PROTECT,"utf16le").toString("base64")],{input,timeout:15000,windowsHide:true});
        assert(result.status===0&&result.stderr.length===0,"Fixture DPAPI encryption failed");
        return Buffer.from(result.stdout.toString(),"base64");
    } finally { input.fill(0); }
}

const root=fs.mkdtempSync(path.join(process.argv[2],"BKL046-R3-dpapi-"));
try {
    const {privateKey,publicKey}=crypto.generateKeyPairSync("ed25519");
    const der=privateKey.export({format:"der",type:"pkcs8"});
    const payload=Buffer.from(der.toString("base64"),"ascii");
    const operatorSealed=seal(der);
    der.fill(0);
    let sealed;
    try { sealed=seal(payload); } finally { payload.fill(0); }
    const blobPath=path.join(root,"fixture.dpapi");
    const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
    fs.writeFileSync(blobPath,sealed,{flag:"wx"});
    const key=openDpapiKey({role:"arb",blobPath,installedBlobSha256:sha(sealed)});
    const sample=Buffer.from("DSG-SHARED test only");
    assert(crypto.verify(null,sample,publicKey,crypto.sign(null,sample,key)));
    assert.throws(()=>openDpapiKey({role:"arb",blobPath,installedBlobSha256:"0".repeat(64)}),/ZTF_DPAPI_BLOB_PIN/);
    const bad=Buffer.from(sealed);
    bad[bad.length-1]^=1;
    const modified=path.join(root,"modified.dpapi");
    fs.writeFileSync(modified,bad,{flag:"wx"});
    assert.throws(()=>openDpapiKey({role:"arb",blobPath:modified,installedBlobSha256:sha(bad)}),/ZTF_DPAPI_UNSEAL/);
    const malformed=seal(Buffer.from("invalid ascii"));
    const malformedFile=path.join(root,"wrong-format.dpapi");
    fs.writeFileSync(malformedFile,malformed,{flag:"wx"});
    assert.throws(()=>openDpapiKey({role:"arb",blobPath:malformedFile,installedBlobSha256:sha(malformed)}),/ZTF_DPAPI_BASE64/);
    const operatorBlobPath=path.join(root,"operator.dpapi");
    fs.writeFileSync(operatorBlobPath,operatorSealed,{flag:"wx"});
    const operatorArgs={blobPath:operatorBlobPath,installedBlobSha256:sha(operatorSealed)};
    const operatorKey=openDpapiKey({role:"operator",...operatorArgs});
    assert(crypto.verify(null,sample,publicKey,crypto.sign(null,sample,operatorKey)));
    assert.throws(()=>openDpapiKey({role:"arb",...operatorArgs}),/ZTF_DPAPI_BASE64/);
    assert.throws(()=>openDpapiKey({role:"operator",blobPath,installedBlobSha256:sha(sealed)}),/ZTF_DPAPI_INVALID_KEY/);
    assert.throws(()=>openDpapiKey({role:"wrong",...operatorArgs}),/ZTF_DPAPI_ROLE/);
    console.log(JSON.stringify({fixtureChecks:8,host:process.env.COMPUTERNAME,
        windowsSession:process.env.SESSIONNAME??null,dpapi:"CurrentUser",productionVaultRead:false,
        scmStarted:false,admissionRequested:false,pixInsightStarted:false},null,2));
} finally {
    for(const entry of fs.readdirSync(root)) fs.unlinkSync(path.join(root,entry));
    fs.rmdirSync(root);
}
