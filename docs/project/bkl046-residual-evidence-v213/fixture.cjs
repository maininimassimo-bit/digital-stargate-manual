"use strict";
const fs=require("node:fs"), path=require("node:path"), c=require("node:crypto");
const root=process.argv[2];
const keys=Object.fromEntries(["ARB","RQ","DEPLOY"].map(role=>[role,c.generateKeyPairSync("ed25519")]));
const trust={schema:"BKL046_DRIZZLE_AUTHORITY_TRUST_V1"};
for(const [role,key] of Object.entries(keys))
    trust[role]=key.publicKey.export({type:"spki",format:"der"}).toString("base64");
function put(name,value){
    const raw=JSON.stringify(value);
    fs.writeFileSync(path.join(root,name+".json"),raw,{flag:"wx"});
    return c.createHash("sha256").update(raw).digest("hex");
}
function sign(role,body){
    return put(role,{body,signature:c.sign(null,Buffer.from(JSON.stringify(body)),keys[role].privateKey).toString("base64")});
}
const common={operation:"BKL046_DRIZZLE_LAYOUT_DSG_SHARED_001",host:"DSG-SHARED",
    subjectSha256:process.argv[4],issuedMs:Date.now()-1000,expiresMs:Date.now()+120000};
const trustPin=put("trust",trust);
const arbSha256=sign("ARB",{...common,role:"ARB",schema:"BKL046_DRIZZLE_EXACT_REVIEW_V1",decision:"APPROVED"});
const rqSha256=sign("RQ",{...common,role:"RQ",schema:"BKL046_DRIZZLE_EXACT_REVIEW_V1",decision:"APPROVED",arbSha256});
sign("DEPLOY",{...common,schema:"BKL046_DRIZZLE_EXACT_DEPLOYMENT_V1",arbSha256,rqSha256,
    providerSha256:"b".repeat(64),r4ManifestSha256:process.argv[3]});
console.log(trustPin);
