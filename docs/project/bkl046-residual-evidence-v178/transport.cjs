"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");

const sha=raw=>createHash("sha256").update(raw).digest("hex");
const hashPattern=/^[0-9a-f]{64}$/;
const arm="(?:identity|centered)-[ab]-float(?:32|64)";
const plane=new RegExp("^"+arm+"\\.(?:integration|weight)\\.f32le$");
const receipt=new RegExp("^"+arm+"\\.(?:intent|outputs|cleanup)\\.json$");
const link=new RegExp("^"+arm+"\\.(?:integration|weight)\\.f32le\\.layout-link\\.json$");
const layout=Buffer.from("0000803f000000800000003e","hex");
const MAX=32768;
const names=["open","put","read"];

function fields(value,keys) {
    return value && typeof value==="object" && !Array.isArray(value) &&
        Object.keys(value).length===keys.length && keys.every(key=>Object.hasOwn(value,key));
}

function fileIdentity(st) {
    return [st.dev,st.ino,st.nlink,st.size,st.mtimeNs,st.ctimeNs];
}

function rootIdentity(root) {
    const raw=fs.lstatSync(root,{bigint:true});
    assert(raw.isDirectory()&&!raw.isSymbolicLink(),"root type");
    assert.equal(fs.realpathSync.native(root),path.normalize(root),"root path");
    return [raw.dev,raw.ino];
}

function readStable(file,ceiling) {
    const before=fs.lstatSync(file,{bigint:true});
    assert(before.isFile()&&!before.isSymbolicLink()&&before.nlink===1n&&
           before.size>0n&&before.size<=BigInt(ceiling),"record type or size");
    const fd=fs.openSync(file,"r");
    try {
        const tuple=fileIdentity(before);
        assert.deepEqual(fileIdentity(fs.fstatSync(fd,{bigint:true})),tuple,"file changed before read");
        const raw=fs.readFileSync(fd);
        assert.equal(BigInt(raw.length),before.size);
        assert.deepEqual(fileIdentity(fs.fstatSync(fd,{bigint:true})),tuple,"file changed during read");
        assert.deepEqual(fileIdentity(fs.lstatSync(file,{bigint:true})),tuple,"file replaced during read");
        return raw;
    } finally {
        fs.closeSync(fd);
    }
}

function limit(leaf) {
    if (plane.test(leaf)) return 16384;
    if (leaf==="layout.f32le") return 12;
    if (leaf==="attempt.json"||leaf==="terminal.json"||receipt.test(leaf)||link.test(leaf)) return 8192;
    return 0;
}

function createDrizzleOutputTransport({root,binding,readAuthority}) {
    assert(path.isAbsolute(root)&&typeof readAuthority==="function","host storage scope");
    assert(fields(binding,["reservation","pid","creationFiletime","descriptorSha256","bindingSha256"]),
           "request binding fields");
    assert(typeof binding.reservation==="string"&&
           /^[0-9a-f-]{36}$/.test(binding.reservation),"reservation encoding");
    assert(Number.isSafeInteger(binding.pid)&&binding.pid>0&&typeof binding.creationFiletime==="string"&&
           /^[1-9][0-9]{14,19}$/.test(binding.creationFiletime),"process identity");
    assert([binding.descriptorSha256,binding.bindingSha256].every(x=>hashPattern.test(x)),"binding pins");
    const identity=rootIdentity(root);
    const generation=readAuthority(binding);
    assert(typeof generation==="string"&&hashPattern.test(generation),"verified initial authority");
    const check=()=>{
        assert.deepEqual(rootIdentity(root),identity,"output root replaced");
        assert.equal(readAuthority(binding),generation,"authority no longer current");
    };
    const committed=new Map();
    let next=1,state="NEW";
    const read=(leaf)=>{
        assert(committed.has(leaf),"file not committed by this transport");
        const raw=readStable(path.join(root,leaf),limit(leaf));
        assert.equal(sha(raw),committed.get(leaf),"committed bytes changed");
        return raw;
    };
    return function handle(line) {
        assert.notEqual(state,"FAILED","transport retained after earlier failure");
        try {
            assert(Buffer.isBuffer(line)&&line.length>0&&line.length<=MAX&&
                   line.every(x=>x>=32&&x<=126),"ASCII frame");
            const msg=JSON.parse(line.toString("ascii"));
            assert(fields(msg,["seq","action","args"])&&msg.seq===next++&&
                   names.includes(msg.action),"transport sequence");
            check();
            if (msg.action==="open") {
                assert(state==="NEW","duplicate open");
                assert(fields(msg.args,Object.keys(binding))&&
                       Object.keys(binding).every(key=>msg.args[key]===binding[key]),"foreign binding");
                state="BOUND";
                return {seq:msg.seq,ok:true,authorityGeneration:generation};
            }
            assert(state==="BOUND","open required");
            const {leaf}=msg.args;
            assert(typeof leaf==="string"&&limit(leaf)>0,"invalid output leaf");
            if (msg.action==="read") {
                assert(fields(msg.args,["leaf"]),"read fields");
                const raw=read(leaf);
                check();
                return {seq:msg.seq,ok:true,leaf,sha256:sha(raw),base64:raw.toString("base64")};
            }
            assert(fields(msg.args,["leaf","sha256","base64"])&&!committed.has(leaf),"write fields or duplicate");
            const bytes=Buffer.from(msg.args.base64,"base64");
            assert(bytes.toString("base64")===msg.args.base64&&bytes.length>0&&bytes.length<=limit(leaf)&&
                   sha(bytes)===msg.args.sha256,"payload integrity");
            if (plane.test(leaf))
                assert(bytes.length===16384&&committed.has("layout.f32le"),"plane scope or missing layout");
            if (leaf==="layout.f32le")
                assert(bytes.equals(layout),"byte-layout witness");
            if (limit(leaf)===8192) {
                const {context}=JSON.parse(bytes);
                assert(context && context.reservation===binding.reservation&&context.childPid===binding.pid&&
                       context.childCreationFiletime===binding.creationFiletime&&
                       context.descriptorSha256===binding.descriptorSha256&&
                       context.bindingSha256===binding.bindingSha256,"receipt context");
            }
            const target=path.join(root,leaf);
            const fd=fs.openSync(target,"wx");
            try {
                fs.writeFileSync(fd,bytes);
                fs.fsyncSync(fd);
            } finally {
                fs.closeSync(fd);
            }
            assert(readStable(target,limit(leaf)).equals(bytes),"exclusive write readback");
            check();
            committed.set(leaf,sha(bytes));
            return {seq:msg.seq,ok:true,leaf,sha256:sha(bytes),size:bytes.length};
        } catch (error) {
            state="FAILED";
            throw error;
        }
    };
}

async function serve(input,output,handle) {
    let pending=Buffer.alloc(0);
    for await (const chunk of input) {
        let from=0;
        while (from<chunk.length) {
            const cut=chunk.indexOf(10,from);
            const last=cut<0?chunk.length:cut;
            const piece=chunk.subarray(from,last);
            assert(pending.length+piece.length<=MAX,"partial frame limit");
            pending=Buffer.concat([pending,piece]);
            if (cut<0) break;
            const body=handle(pending);
            await new Promise((resolve,reject)=>output.write(JSON.stringify(body)+"\n",
                err=>err?reject(err):resolve()));
            pending=Buffer.alloc(0);
            from=cut+1;
        }
    }
    assert.equal(pending.length,0,"truncated frame");
}

module.exports={createDrizzleOutputTransport,serve};
