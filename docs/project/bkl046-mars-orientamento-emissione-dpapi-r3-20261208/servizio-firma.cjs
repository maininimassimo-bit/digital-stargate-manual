"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const path=require("node:path");
const {canonical}=require("./prepara-ricevute.cjs");
const {issueInstalledRole}=require("./adattatore-firma.cjs");
const {ordinary,readReceipt}=require("./pubblica-ricevuta.cjs");
const {openDpapiKey}=require("./custodia-dpapi.cjs");

const PIN=/^[a-f0-9]{64}$/;
const ROLES=["arb","rq","deployment","operator"];
const INPUTS=["policy.json","trust.json","subject.json","comment.json","arb-decision.json","rq-decision.json"];
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function exact(data,names){
    assert(data&&typeof data==="object"&&!Array.isArray(data)&&Object.keys(data).length===names.length&&
        names.every(name=>Object.hasOwn(data,name)),"ZTF_WORKER_FIELDS");
}

function digest(value){
    return typeof value==="string"&&PIN.test(value);
}

function canonicalJson(raw){
    const value=JSON.parse(raw.toString("utf8"));
    assert.equal(raw.toString("utf8"),canonical(value),"ZTF_WORKER_CANONICAL");
    return value;
}

function issueServiceReceipt({role,bundleDirectory,bundleSha256}){
    assert(ROLES.includes(role)&&digest(bundleSha256),"ZTF_WORKER_ARGUMENTS");
    const directory=path.resolve(bundleDirectory);
    ordinary(directory,"directory");
    const descriptor=readReceipt(path.join(directory,"worker.json"));
    assert.equal(sha(descriptor),bundleSha256,"ZTF_WORKER_BUNDLE_PIN");

    const config=canonicalJson(descriptor);
    exact(config,["schema","role","commentId","outputRoot","vaultBlob","vaultBlobSha256","inputSha256"]);
    assert(config.schema==="ZTF_ORIENTATION_WINDOWS_ISSUER_V1"&&config.role===role&&
        Number.isSafeInteger(config.commentId)&&config.commentId>0&&digest(config.vaultBlobSha256),
        "ZTF_WORKER_BINDING");
    for(const location of [config.outputRoot,config.vaultBlob]){
        assert(typeof location==="string"&&/^[A-Za-z]:[\\/]/.test(location)&&
            path.resolve(location)===path.normalize(location)&&!location.split(/[\\/]/).some(part=>part===".."),
            "ZTF_WORKER_LOCAL_PATH");
    }

    exact(config.inputSha256,INPUTS);
    const input=Object.fromEntries(INPUTS.map(name=>{
        assert(digest(config.inputSha256[name]),"ZTF_WORKER_INPUT_PIN");
        const raw=readReceipt(path.join(directory,name));
        assert.equal(sha(raw),config.inputSha256[name],"ZTF_WORKER_INPUT_PIN");
        return [name,raw];
    }));
    return issueInstalledRole({
        role,policyRaw:input["policy.json"],installedPolicySha256:config.inputSha256["policy.json"],
        reviewDecisionRaw:{ARB:input["arb-decision.json"],RQ:input["rq-decision.json"]},
        trustRaw:input["trust.json"],subjectRaw:input["subject.json"],
        authenticatedComment:canonicalJson(input["comment.json"]),commentId:config.commentId,
        protectedOutputRoot:config.outputRoot,
        openRoleKey:()=>openDpapiKey({
            role,blobPath:config.vaultBlob,installedBlobSha256:config.vaultBlobSha256
        })
    });
}

module.exports={issueServiceReceipt};
