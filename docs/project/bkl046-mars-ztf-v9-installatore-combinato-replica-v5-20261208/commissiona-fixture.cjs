"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {spawnSync}=require("node:child_process");

const ROLE_NAMES={arb:"Arb",rq:"Rq",deployment:"Dep",operator:"Op"};
const PROTECT = String.raw`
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
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function writeNew(file,raw){
    const handle=fs.openSync(file,"wx");
    try {
        fs.writeFileSync(handle,raw);
        fs.fsyncSync(handle);
    } finally { fs.closeSync(handle); }
}

function enrollFixture({role,nonce,service,custody,output}){
    assert(Object.hasOwn(ROLE_NAMES,role)&&/^[a-f0-9]{24}$/.test(nonce)&&
        service==="DSGZtfR3"+ROLE_NAMES[role]+nonce,"ZTF_COMMISSION_SCOPE");
    const {publicKey,privateKey}=crypto.generateKeyPairSync("ed25519");
    const der=privateKey.export({format:"der",type:"pkcs8"});
    const plain=role==="operator"?der:Buffer.from(der.toString("base64"),"ascii");
    const input=Buffer.from(plain.toString("base64"),"ascii");
    let sealed;
    try {
        const windows=process.env.SystemRoot;
        assert(process.platform==="win32"&&/^[A-Za-z]:\\Windows$/i.test(windows),"ZTF_COMMISSION_HOST");
        const exe=path.join(windows,"System32","WindowsPowerShell","v1.0","powershell.exe");
        const child=spawnSync(exe,["-NoProfile","-NonInteractive","-EncodedCommand",
            Buffer.from(PROTECT,"utf16le").toString("base64")],{
            input,env:{SystemRoot:windows,WINDIR:windows},windowsHide:true,timeout:15000,maxBuffer:8192
        });
        assert(!child.error&&child.status===0&&child.stderr.length===0,"ZTF_COMMISSION_DPAPI");
        sealed=Buffer.from(child.stdout.toString(),"base64");
        assert(sealed.length>0&&sealed.length<=4096,"ZTF_COMMISSION_BLOB");
    } finally {
        der.fill(0);
        plain.fill(0);
        input.fill(0);
    }
    const challenge=Buffer.from(["ZTF_R3_SCM_FIXTURE",nonce,role,service,sha(sealed)].join("|"));
    const proof={
        schema:"ZTF_ORIENTATION_SCM_FIXTURE_KEY_V1",role,nonce,service,blobSha256:sha(sealed),
        spki:publicKey.export({format:"der",type:"spki"}).toString("base64"),
        signature:crypto.sign(null,challenge,privateKey).toString("base64")
    };
    writeNew(path.join(custody,"fixture.dpapi"),sealed);
    writeNew(path.join(output,"enrolled.json"),Buffer.from(JSON.stringify(proof)));
    return proof;
}

if(require.main===module){
    const [role,nonce,service]=process.argv.slice(2);
    assert(process.argv.length===5&&/^[a-f0-9]{24}$/.test(nonce)&&
        path.resolve(__dirname).toLowerCase()===path.join("C:/Program Files/DSG-MARS-ZTF-R3-Lab",nonce).toLowerCase(),
        "ZTF_COMMISSION_LOCATION");
    enrollFixture({role,nonce,service,custody:path.join(__dirname,"custody",role),
        output:path.join(__dirname,"out",role)});
}

module.exports={enrollFixture};
