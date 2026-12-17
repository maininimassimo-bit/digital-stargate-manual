"use strict";

const fs=require("node:fs");
const {collectOrientation,runNativeOrientationProbe}=require("./sonda-orientamento.js");
const crypto=require("node:crypto");
const data=JSON.parse(fs.readFileSync(0,"utf8"));
let openings=0,closures=0,checks=0;
const read=path=>Object.values(data.plan.fields).find(row=>row.path===path);
const lib={
    assertCurrentAdmission:()=>++checks!==data.failAt,
    assertProfileCustody:()=>true,
    originalPid:()=>1234,
    readHeldInput(path){
        const {input:{sha256,byteLength}}=read(path).reference;
        return {sha256,byteLength};
    },
    openReadOnly(path){
        ++openings;
        const {field,reference:{width,height}}=read(path);
        const part=data.samples[field];
        return [{
            hasAstrometricSolution:true,
            mainView:{image:{width,height,numberOfChannels:1,isReal:true,sample:(x,y)=>part.pixel[x+","+y]}},
            imageToCelestial:(x,y)=>{
                const [ra,dec]=part.world[x+","+y];
                return {x:ra,y:dec};
            }
        }];
    },
    closeProbeWindow(){++closures;}
};
global.FileInfo=class{constructor(path){this.size=fs.statSync(path).size;}};
global.File={readFile:path=>fs.readFileSync(path)};
global.CryptographicHash=class{
    static get SHA256(){return 1;}
    hash(raw){return {toHex:()=>crypto.createHash("sha256").update(raw).digest("hex")};}
};
global.ImageWindow={open(path,id,hints,allow){
    if(id!=="" || hints!=="no-normalize non-interactive verbosity 0" || allow!==true)
        throw Error("FIXTURE_NATIVE_OPEN");
    return lib.openReadOnly(path).map(window=>({...window,forceClose:lib.closeProbeWindow}));
}};
let report=null,reason=null;
try{
    if(data.useNativeAdapter)
        report=runNativeOrientationProbe(data.scope,data.plan,{...lib,assertInputHeld:path=>Boolean(read(path)),
            publishObservation:()=>true});
    else
        report=collectOrientation(data.scope,data.plan,lib);
}catch(error){reason=error.message;}
console.log(JSON.stringify({report,reason,openings,closures}));
