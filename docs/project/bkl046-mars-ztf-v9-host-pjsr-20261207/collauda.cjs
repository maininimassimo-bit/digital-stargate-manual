"use strict";
const fs=require("node:fs"), vm=require("node:vm"), crypto=require("node:crypto"), assert=require("node:assert/strict");
const input=JSON.parse(fs.readFileSync(0,"utf8"));
let opens=0, closes=0;
class PjsrFile {
    get isOpen(){return this.handle!==undefined;}
    get size(){return fs.fstatSync(this.handle).size;}
    static exists(name){return fs.existsSync(name);}
    openForReading(name){this.handle=fs.openSync(name,"r");opens++;}
    openForReadWrite(name){this.handle=fs.openSync(name,"r+");opens++;}
    read(type,size){
        assert.equal(type,1);
        const data=Buffer.alloc(size);
        const count=fs.readSync(this.handle,data,0,size,null);
        return data.subarray(0,count);
    }
    write(data,type){
        assert.equal(type,1);
        assert.equal(fs.writeSync(this.handle,data),data.length);
    }
    close(){fs.closeSync(this.handle);this.handle=undefined;closes++;}
}
class Hash {
    static SHA256=1;
    hash(bytes){return {toHex:()=>crypto.createHash("sha256").update(bytes).digest("hex")};}
}
const context=vm.createContext({File:PjsrFile,DataType_ByteArray:1,
    FileInfo:class{constructor(path){this.size=fs.statSync(path).size;}},
    CryptographicHash:Hash,ByteArray:{stringToUTF8:x=>Buffer.from(x,"utf8")},FilterManager:class {}});
const {makeBkl046ZtfNativeHost}=vm.runInContext(fs.readFileSync(__dirname+"/host_nativo.js","utf8")+
    "\n({makeBkl046ZtfNativeHost});",context);
const operation="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC", d="d".repeat(64), nonce="e".repeat(32);
const scope={operation,request:"fixture",session:2,subjectSha256:d,reservation:input.reservation};
const original={buildStages:()=>true};
const config={nativeProfile:{slot:221,reservation:scope.reservation},nonce,handoff:{bindingSha256:d}};
const host=makeBkl046ZtfNativeHost(input.root,original,config);
const plan={scope,nonce,signedBindingSha256:d,xspd:{slot:221,reservation:scope.reservation,
    directory:input.root+"/",fragment:input.root+"/ztf-fragment.xspd"},fields:{M20:{invocation:"fixture-M20"}}};
assert.equal(host.library.buildStages(),true);
assert.equal(host.parent.assertPinnedInputs(scope,plan),false);
assert.equal(host.parent.assertCurrentAdmission(scope),true);
assert.equal(host.parent.assertPinnedInputs(scope,{...plan,xspd:{...plan.xspd,slot:220}}),false);
assert.equal(host.parent.assertPinnedInputs(scope,plan),true);
assert.equal(host.parent.assertPinnedInputs(scope,{...plan}),false);
assert.equal(host.parent.assertCurrentAdmission({...scope,session:3}),false);
const items=Object.fromEntries(["baseline","gaia","model","treatment"]
    .map(objectId=>[objectId,{objectId,byteLength:1,sha256:d}]));
const consent={invocation:plan.fields.M20.invocation,startSha256:d};
assert.equal(host.parent.assertM20Continuation(scope,consent),false);
assert.equal(host.parent.assertOrionReadyForPublication(scope,{...items,model:items.baseline}),false);
assert.equal(host.parent.assertOrionReadyForPublication(scope,items),true);
assert.equal(host.parent.assertM20Continuation(scope,consent),true);
assert.equal(host.parent.assertM20Continuation(scope,{...consent,startSha256:"f".repeat(64)}),false);
assert.throws(()=>host.parent.attestOrion(scope,{...items,model:items.baseline},consent),/CUSTODY/);
assert.equal(host.parent.attestOrion(scope,items,consent).sameOriginalCustody,true);
assert.throws(()=>host.parent.attestOrion(scope,items,consent),/CUSTODY/);
const io=host.runtime.io;
assert.throws(()=>io.read(input.root+"/outside.xspd"),/XSPD_PATH/);
assert.throws(()=>io.size(input.root+"/filters-after.xspd"),/XSPD_SIZE/);
assert.equal(io.hashBytes(io.read(plan.xspd.fragment)),input.digest);
assert.equal(io.exists(input.root+"/filters-before.xspd"),false);
assert.throws(()=>host.library.openLocalPipe(input.endpoint+"\n"),/PIPE_ENDPOINT/);
const connection=host.runtime.openLocalPipe(input.endpoint);
assert.throws(()=>connection.send("hello\n"),/PIPE_FRAME/);
connection.send("hello");
assert.equal(connection.receiveAcceptance(),'{"result":"ok"}');
connection.send("second");
assert.throws(()=>connection.receiveAcceptance(),/PIPE_LENGTH/);
connection.close();
connection.close();
assert.equal(opens,closes);
console.log(JSON.stringify({profileAndPublication:"OK",xspdScope:"OK",realPipeWithFileDouble:true,opens,closes}));
