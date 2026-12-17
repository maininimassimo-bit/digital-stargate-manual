"use strict";

const assert=require("node:assert/strict");
const {spawn}=require("node:child_process");
const fs=require("node:fs");
const path=require("node:path");
const {publishReceipt}=require("./pubblica-ricevuta.cjs");

const batchSha256="a".repeat(64);
const makeArgs=(root,receipt)=>({protectedDirectory:path.join(root,"arb"),role:"arb",batchSha256,
    receipt:Buffer.from(receipt)});
if(process.argv[2]==="child"){
    let data="";
    process.stdin.setEncoding("utf8").on("data",chunk=>{data+=chunk;}).on("end",()=>{
        try {
            const result=publishReceipt(makeArgs(process.argv[3],data));
            process.stdout.write(result.status);
        } catch (error) {
            if(error.message!=="ZTF_PUBLISH_RECEIPT_CONFLICT") throw error;
            process.stdout.write("CONFLICT");
        }
    });
} else {
    function runChild(root,receipt){
        return new Promise((resolve,reject)=>{
            const child=spawn(process.execPath,[__filename,"child",root],{windowsHide:true});
            const buffers=[];
            child.stdout.on("data",data=>buffers.push(data));
            child.stderr.on("data",data=>process.stderr.write(data));
            child.on("error",reject);
            child.on("close",code=>{
                if(code===0) resolve(Buffer.concat(buffers).toString());
                else reject(Error("Child exit "+code));
            });
            child.stdin.end(receipt);
        });
    }

    async function main(){
        const root=fs.mkdtempSync(path.join(process.argv[2],"BKL046-R3-receipts-"));
        const role=path.join(root,"arb");
        fs.mkdirSync(role);
        const first=makeArgs(root,'{"test":"same"}');
        const other=makeArgs(root,'{"test":"other"}');
        const receipt=path.join(role,batchSha256+".json");
        try {
            fs.writeFileSync(path.join(role,".interrupted.partial"),"incomplete",{flag:"wx"});
            const run=await Promise.all(Array.from({length:8},()=>runChild(root,first.receipt)));
            assert.equal(run.filter(status=>status==="PUBLISHED").length,1);
            assert.equal(run.filter(status=>status==="EXISTING").length,7);
            assert.deepEqual(fs.readFileSync(receipt),first.receipt);
            assert.equal(publishReceipt(first).status,"EXISTING");
            assert.throws(()=>publishReceipt(other),/ZTF_PUBLISH_RECEIPT_CONFLICT/);
            assert.deepEqual(fs.readFileSync(receipt),first.receipt);
            assert.throws(()=>publishReceipt({...first,role:"rq"}),/ZTF_PUBLISH_ROLE_DIRECTORY/);

            fs.unlinkSync(receipt);
            const competing=await Promise.all([runChild(root,first.receipt),runChild(root,other.receipt)]);
            assert.deepEqual(competing.slice().sort(),["CONFLICT","PUBLISHED"]);
            const winner=competing[0]==="PUBLISHED"?first:other;
            assert.deepEqual(fs.readFileSync(receipt),winner.receipt);
            const children=fs.readdirSync(role).sort();
            assert.deepEqual(children,[".interrupted.partial",batchSha256+".json"]);
            console.log(JSON.stringify({volume:path.parse(root).root,cases:[
                "pre-existing interrupted write ignored","eight concurrent equal receipts have one publication",
                "retry returns existing","conflicting existing receipt preserved","wrong role directory refused",
                "concurrent different receipts have one winner","attempt temporary leaves cleaned"
            ],productionFilesChanged:false,admissionRequested:false,pixInsightStarted:false},null,2));
        } finally {
            for(const name of fs.readdirSync(role)) fs.unlinkSync(path.join(role,name));
            fs.rmdirSync(role);
            fs.rmdirSync(root);
        }
    }

    main().catch(error=>{console.error(error);process.exitCode=1;});
}
