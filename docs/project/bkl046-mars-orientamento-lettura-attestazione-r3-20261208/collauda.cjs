"use strict";

const assert=require("node:assert/strict");
const fs=require("node:fs");
const {attestationMatches}=require("./leggi-attestazione.cjs");

const [subjectFile,trustFile,draftFile]=process.argv.slice(2);
const trustRaw=fs.readFileSync(trustFile),subjectRaw=fs.readFileSync(subjectFile);
const comment={
    id:1,user:{id:304545711,login:"maininimassimo-bit"},author_association:"OWNER",updated_at:"2026-12-08T12:00:00Z",
    issue_url:"https://api.github.com/repos/maininimassimo-bit/digital-stargate-manual/issues/659",
    html_url:"https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-1",
    body:fs.readFileSync(draftFile,"utf8")
};
const read=(pages,getComment=()=>assert.fail("Unexpected direct reread"))=>
    attestationMatches({pages,trustRaw,subjectRaw,getComment});
const previous={...comment,id:2,body:"Historical v12"};
assert.deepEqual(read([[previous]]),{checkedComments:1,matches:[]});
assert.equal(read([[previous],[comment]],id=>{
    assert.equal(id,1);
    return comment;
}).matches[0].comment.body,comment.body);
assert.deepEqual(read([[{...comment,author_association:"COLLABORATOR"}]]).matches,[]);
assert.deepEqual(read([[{...comment,issue_url:comment.issue_url.replace("/659","/658")}]]).matches,[]);
assert.throws(()=>read([[comment],[comment]]),/ZTF_GH_COMMENT_IDS/);
assert.throws(()=>read([[comment]],()=>({...comment,body:comment.body+"\n"})),/ZTF_GH_COMMENT_CHANGED/);
assert.throws(()=>read([[comment]],()=>({...comment,updated_at:"2026-12-08T12:01:00Z"})),/ZTF_GH_COMMENT_CHANGED/);
assert.throws(()=>read([[comment]],()=>({...comment,html_url:comment.html_url.replace("/659","/658")})),
    /ZTF_GH_COMMENT_CHANGED/);
console.log(JSON.stringify({fixtureChecks:8,productionAttestationCreated:false},null,2));
