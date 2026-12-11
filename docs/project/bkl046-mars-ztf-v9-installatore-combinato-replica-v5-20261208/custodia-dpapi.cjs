"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const path=require("node:path");
const {spawnSync}=require("node:child_process");
const {readReceipt}=require("./pubblica-ricevuta.cjs");

const PIN=/^[a-f0-9]{64}$/;
const B64=/^[A-Za-z0-9+/]+={0,2}$/;
const UNSEAL=String.raw`
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Add-Type -AssemblyName System.Security
$sealed=[Convert]::FromBase64String([Console]::In.ReadToEnd())
$raw=[Security.Cryptography.ProtectedData]::Unprotect($sealed,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
try {
    $out=[Console]::OpenStandardOutput()
    $out.Write($raw,0,$raw.Length)
    $out.Flush()
} finally {
    [Array]::Clear($raw,0,$raw.Length)
}
`;
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function localWindowsPowerShell(){
    const windows=process.env.SystemRoot;
    assert(process.platform==="win32"&&typeof windows==="string"&&/^[A-Za-z]:\\Windows$/i.test(windows),
        "ZTF_DPAPI_WINDOWS");
    return {windows,executable:path.join(windows,"System32","WindowsPowerShell","v1.0","powershell.exe")};
}

function decodePkcs8(raw,role){
    let der;
    try {
        assert(raw.length>0&&raw.length<=256,"ZTF_DPAPI_PAYLOAD_SIZE");

        if(role==="operator"){
            der=raw;
        }else{
            const encoded=raw.toString("latin1");
            assert(B64.test(encoded),"ZTF_DPAPI_BASE64");
            der=Buffer.from(encoded,"base64");
            assert(der.length>0&&der.toString("base64")===encoded,"ZTF_DPAPI_BASE64");
        }
        const key=crypto.createPrivateKey({key:der,format:"der",type:"pkcs8"});
        assert.equal(key.asymmetricKeyType,"ed25519","ZTF_DPAPI_KEY_TYPE");
        return key;
    } catch (error) {
        if(typeof error.message==="string"&&/^ZTF_DPAPI_[A-Z0-9_]+$/.test(error.message)) throw error;
        throw Error("ZTF_DPAPI_INVALID_KEY");
    } finally {
        if(der) der.fill(0);
        raw.fill(0);
    }
}

function openDpapiKey({role,blobPath,installedBlobSha256}){
    assert(["arb","rq","deployment","operator"].includes(role),"ZTF_DPAPI_ROLE");
    assert(typeof installedBlobSha256==="string"&&PIN.test(installedBlobSha256),"ZTF_DPAPI_PIN_FORMAT");
    const {windows,executable}=localWindowsPowerShell();
    const sealed=readReceipt(path.resolve(blobPath));
    assert(sealed.length<=4096&&sha(sealed)===installedBlobSha256,"ZTF_DPAPI_BLOB_PIN");
    const result=spawnSync(executable,["-NoProfile","-NonInteractive","-EncodedCommand",
        Buffer.from(UNSEAL,"utf16le").toString("base64")],{
        input:Buffer.from(sealed.toString("base64"),"ascii"),maxBuffer:8192,timeout:15000,
        env:{SystemRoot:windows,WINDIR:windows},windowsHide:true
    });
    try {
        assert(!result.error&&result.status===0&&Buffer.isBuffer(result.stdout)&&
            Buffer.isBuffer(result.stderr)&&result.stderr.length===0,"ZTF_DPAPI_UNSEAL");
        return decodePkcs8(result.stdout,role);
    } finally {
        if(Buffer.isBuffer(result.stdout)) result.stdout.fill(0);
        if(Buffer.isBuffer(result.stderr)) result.stderr.fill(0);
    }
}

module.exports={openDpapiKey};

