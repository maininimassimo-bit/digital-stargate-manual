"use strict";
const fs=require("node:fs"), path=require("node:path"), c=require("node:crypto");
const {serve}=require("./console_wire.cjs");
const [root,scenario]=process.argv.slice(2);
const der=key=>key.export({type:"spki",format:"der"}).toString("base64");
const owner=c.generateKeyPairSync("ed25519"), peer=c.generateKeyPairSync("ed25519");
const ownerPrivateFile=path.join(root,"test-owner.pem");
fs.writeFileSync(ownerPrivateFile,owner.privateKey.export({type:"pkcs8",format:"pem"}),{flag:"wx"});
const policy={directory:root,ownerPrivateFile,ownerPublic:der(owner.publicKey),peerPublic:der(peer.publicKey),
    sessionNonce:"a".repeat(64),subjectSha256:"b".repeat(64)};
fs.writeFileSync(path.join(root,"policy-fixture.json"),JSON.stringify(policy),{flag:"wx"});
serve(policy,peer.privateKey,async ticket=>{
    const console=Buffer.from("fixture native marker");
    return {console,consoleSha256:c.createHash("sha256").update(console).digest("hex"),receiptSha256:"c".repeat(64),
        frameSha256:"d".repeat(64),observedUTC:new Date(scenario==="stale"?ticket.started-1:Date.now()).toISOString()};
},Date.now()+9000).catch(error=>{console.error(error);process.exitCode=1;});
