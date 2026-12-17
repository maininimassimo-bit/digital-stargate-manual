"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash,createPublicKey,verify}=require("node:crypto");

const OPERATION="BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001";
const HOST="DSG-SHARED";
const hex=/^[a-f0-9]{64}$/;
const digest=raw=>createHash("sha256").update(raw).digest("hex");

function readStable(file) {
    const get=()=>fs.lstatSync(file,{bigint:true});
    const initial=get();
    const same=stat=>["dev","ino","size","mtimeNs","ctimeNs","nlink"].every(key=>stat[key]===initial[key]);
    assert(initial.isFile() && !initial.isSymbolicLink() && initial.nlink===1n &&
        initial.size>0n && initial.size<=65536n,"invalid authority file");
    const fd=fs.openSync(file,"r");
    try {
        assert(same(fs.fstatSync(fd,{bigint:true})),"authority changed while opening");
        const raw=Buffer.alloc(Number(initial.size)+1);
        const count=fs.readSync(fd,raw,0,raw.length,0);
        assert(BigInt(count)===initial.size && same(fs.fstatSync(fd,{bigint:true})) && same(get()),
            "authority changed while reading");
        return raw.subarray(0,count);
    } finally {
        fs.closeSync(fd);
    }
}

function key(encoded) {
    const identity=createPublicKey({key:Buffer.from(encoded,"base64"),type:"spki",format:"der"});
    assert.equal(identity.asymmetricKeyType,"ed25519","wrong authority key type");
    assert.equal(identity.export({type:"spki",format:"der"}).toString("base64"),encoded,"noncanonical key");
    return identity;
}

function signed(file, identity) {
    const raw=readStable(file);
    const envelope=JSON.parse(raw);
    assert.deepEqual(Object.keys(envelope).sort(),["body","signature"],"signed envelope fields");
    const signature=Buffer.from(envelope.signature,"base64");
    assert(signature.length===64 && signature.toString("base64")===envelope.signature &&
        verify(null,Buffer.from(JSON.stringify(envelope.body)),identity,signature),"invalid role signature");
    return {body:envelope.body,sha256:digest(raw)};
}

function verifyAuthority(directory, trustedLaunch, now=Date.now()) {
    const {trustSha256,subjectSha256,descriptorSha256,providerSha256,r4ManifestSha256,providerEnrollmentSha256}=trustedLaunch;
    assert(path.isAbsolute(directory) && fs.realpathSync.native(directory)===path.normalize(directory),
        "authority directory differs");
    assert([trustSha256,subjectSha256,descriptorSha256,providerSha256,r4ManifestSha256,providerEnrollmentSha256].every(value=>hex.test(value)),
        "invalid launcher trust pin");
    const trustRaw=readStable(path.join(directory,"trust.json"));
    assert.equal(digest(trustRaw),trustSha256,"launcher trust root differs");
    const trust=JSON.parse(trustRaw);
    assert.equal(trust.schema,"BKL046_DRIZZLE_AUTHORITY_TRUST_V1");
    const roles=["ARB","RQ","DEPLOY"];
    const rawKeys=roles.map(role=>trust[role]);
    assert.equal(new Set(rawKeys).size,roles.length,"authority roles must be independent");
    const identities=rawKeys.map(key);
    const common={operation:OPERATION,host:HOST,subjectSha256,descriptorSha256};
    function context(body) {
        assert(Object.entries(common).every(([field,value])=>body[field]===value),"authority subject or scope differs");
        assert(Number.isSafeInteger(body.issuedMs) && Number.isSafeInteger(body.expiresMs) &&
            body.issuedMs<=now && now<body.expiresMs,"expired or future authority record");
    }
    const arb=signed(path.join(directory,"ARB.json"),identities[0]);
    const rq=signed(path.join(directory,"RQ.json"),identities[1]);
    for(const [role,{body}] of [["ARB",arb],["RQ",rq]]) {
        context(body);
        assert(body.schema==="BKL046_DRIZZLE_EXACT_REVIEW_V2" && body.role===role &&
            body.decision==="APPROVED","exact review approval required");
    }
    assert(rq.body.arbSha256===arb.sha256 && rq.body.issuedMs>=arb.body.issuedMs,"RQ must approve this exact ARB");
    const {body:deployment,sha256:deploymentSha256}=signed(path.join(directory,"DEPLOY.json"),identities[2]);
    context(deployment);
    assert(deployment.schema==="BKL046_DRIZZLE_EXACT_DEPLOYMENT_V2" &&
        deployment.arbSha256===arb.sha256 && deployment.rqSha256===rq.sha256 &&
        deployment.providerSha256===providerSha256 && deployment.r4ManifestSha256===r4ManifestSha256 &&
        deployment.providerEnrollmentSha256===providerEnrollmentSha256 &&
        deployment.issuedMs>=rq.body.issuedMs,"deployment does not bind both reviews and the provider");
    return Object.freeze({...common,arbApproved:true,rqApproved:true,deploymentAuthenticated:true,
        arbSha256:arb.sha256,rqSha256:rq.sha256,deploymentSha256,providerEnrollmentSha256});
}

module.exports={verifyAuthority};
