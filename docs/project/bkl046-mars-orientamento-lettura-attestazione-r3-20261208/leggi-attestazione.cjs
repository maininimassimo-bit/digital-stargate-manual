"use strict";

const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const {spawnSync}=require("node:child_process");
const {canonical,verifyAttestation}=require("./prepara-ricevute.cjs");

const GH="C:/Program Files/GitHub CLI/gh.exe";
const GH_PIN="77437defc10c5cf35ca0d25d626d58a5210de8ad10bf270c02df4630754bcd69";
const REPO="repos/maininimassimo-bit/digital-stargate-manual/issues";
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");

function utc(value){
    return typeof value==="string"&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(value)&&
        !Number.isNaN(Date.parse(value));
}

function attestationMatches({pages,trustRaw,subjectRaw,getComment}){
    assert(Array.isArray(pages)&&pages.length>0&&pages.every(Array.isArray),"ZTF_GH_PAGES");
    const comments=pages.flat();
    assert(comments.every(comment=>Number.isSafeInteger(comment?.id)&&comment.id>0)&&
        new Set(comments.map(comment=>comment.id)).size===comments.length,"ZTF_GH_COMMENT_IDS");
    const matches=[];
    for(const comment of comments){
        let first;
        try {
            first=verifyAttestation({comment,commentId:comment.id,trustRaw,subjectRaw});
        } catch(error) {
            if(error.message==="ZTF_EMIT_ATTESTER"||error.message==="ZTF_EMIT_ATTESTATION") continue;
            throw error;
        }
        const reread=getComment(comment.id);
        const second=verifyAttestation({comment:reread,commentId:comment.id,trustRaw,subjectRaw});
        const expectedLink="https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-"+comment.id;
        assert(canonical(second)===canonical(first)&&utc(reread.updated_at)&&
               reread.updated_at===comment.updated_at&&reread.html_url===expectedLink,"ZTF_GH_COMMENT_CHANGED");
        matches.push({
            attestation:second,
            comment:{
                id:reread.id,body:reread.body,issue_url:reread.issue_url,author_association:reread.author_association,
                user:{id:reread.user.id,login:reread.user.login},updated_at:reread.updated_at,html_url:reread.html_url
            }
        });
    }
    return {checkedComments:comments.length,matches};
}

function github(endpoint,flags=[]){
    assert.equal(sha(fs.readFileSync(GH)),GH_PIN,"ZTF_GH_RUNTIME");
    const env={...process.env,GH_PROMPT_DISABLED:"1",GH_NO_UPDATE_NOTIFIER:"1"};
    for (const name of Object.keys(env)){
        if (["GH_DEBUG","DEBUG","GH_FORCE_TTY"].includes(name.toUpperCase())) delete env[name];
    }
    const result=spawnSync(GH,["api","--hostname","github.com","--method","GET",endpoint,...flags],{
        encoding:"utf8",timeout:20000,maxBuffer:8*1024*1024,env,windowsHide:true
    });
    assert(!result.error&&result.status===0,"ZTF_GH_READ_FAILED");
    return JSON.parse(result.stdout);
}

if(require.main===module){
    try{
        const [subjectFile,trustFile]=process.argv.slice(2);
        const subjectRaw=fs.readFileSync(subjectFile),trustRaw=fs.readFileSync(trustFile);
        const pages=github(REPO+"/659/comments?per_page=100",["--paginate","--slurp"]);
        const result=attestationMatches({pages,trustRaw,subjectRaw,getComment:id=>github(REPO+"/comments/"+id)});
        console.log(canonical({
            schema:"ZTF_ORIENTATION_GITHUB_OBSERVATION_V1",subjectSha256:sha(subjectRaw),trustSha256:sha(trustRaw),
            observedAtUtc:new Date().toISOString(),...result
        }));
    } catch (error) {
        const reason=typeof error.message==="string"&&/^ZTF_[A-Z_]+$/.test(error.message)?error.message:"ZTF_GH_INVALID_RESPONSE";
        process.stderr.write(reason+"\n");
        process.exitCode=1;
    }
}

module.exports={attestationMatches};
