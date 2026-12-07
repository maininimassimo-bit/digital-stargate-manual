"use strict";

const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const hash=raw=>createHash("sha256").update(raw).digest("hex");
function need(ok,code){if(!ok) throw Error(code);}

function bind(parts){
    const {inputs,parameters,encoding,pins,geometry,reference,replica}=parts;
    need(inputs.schema==="BKL046_NATIVE_PHOTOMETRY_DATA_MANIFEST_V1" && inputs.nativeLaunchAllowed===false &&
        parameters.schema==="BKL046_PHOTOMETRY_REFERENCE_PARAMETERS_V1" && parameters.nativeLaunchAllowed===false &&
        encoding.schema==="BKL046_PHOTOMETRY_FITS_ENCODING_V1" && encoding.nativeImportVerified===false,
        "SOURCE_AUTHORITY");
    need(parameters.pins["BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json"]===
        parts.inputsSha256,"INPUT_DEPENDENCY");
    const tableByKey=new Map(pins.map(row=>[row.table.field+"/"+row.table.visit,row]));
    const allStars=new Set(), visits=[];
    for(const plan of geometry){
        const {field,visit}=plan;
        const key=field+"/"+visit;
        const fieldEntry=inputs[field], exposure=fieldEntry?.exposures[visit];
        const stamps=tableByKey.get(key);
        const photometry=parameters.visits[field]?.[visit], properties=encoding.visits[key];
        need(exposure && stamps && photometry && properties && !visits.some(row=>row.key===key),"VISIT_JOIN");
        need(plan.fwhm===photometry.fwhmPixels && plan.zeroPoint===photometry.zeroPointMag &&
             plan.saturation===photometry.saturation && photometry.scienceFitsSha256===exposure.sciimg.fitsSha256,
             "PARAMETER_JOIN");
        for (const [mode,role,bitpix] of [["science","sciimg",-32],["mask","mskimg",16]]){
            need(plan.images[mode].sha256===exposure[role].fitsSha256 &&
                properties[role].fitsSha256===plan.images[mode].sha256 &&
                properties[role].bitpix===bitpix && properties[role].bscale===1 && properties[role].bzero===0,
                "FITS_ENCODING_JOIN");
        }
        const ordered=plan.stars.map(row=>row.id);
        need(ordered.length===fieldEntry.sharedStars &&
             JSON.stringify(ordered)===JSON.stringify(Object.keys(fieldEntry.stars).sort()),"STAR_JOIN");
        need(stamps.table.entries.length===2*ordered.length &&
             hash(JSON.stringify(stamps.table))===stamps.tableSha256 &&
             stamps.table.entries.every(([id,role,pin],i)=>id===ordered[Math.floor(i/2)] &&
                 role===(i%2===0 ? "science" : "mask") && /^[0-9a-f]{64}$/.test(pin)),"STAMP_JOIN");
        for(const id of ordered){
            const starKey=key+"/"+id;
            need(!allStars.has(starKey) && reference[starKey] &&
                ["gaussian","empirical"].every(mode=>Number.isFinite(reference[starKey][mode])),"REFERENCE_JOIN");
            allStars.add(starKey);
        }
        visits.push({key,stars:ordered.length,scienceFitsSha256:exposure.sciimg.fitsSha256,
                     maskFitsSha256:exposure.mskimg.fitsSha256,psfSha256:photometry.empiricalPsf.sha256,
                     stampTableSha256:stamps.tableSha256});
    }
    need(visits.length===14 && tableByKey.size===14 && allStars.size===616 &&
        allStars.size===Object.keys(reference).length && Object.keys(encoding.visits).length===14,"PACKAGE_SCOPE");
    need(replica.records.length===2 && replica.records[0].releaseVerified && replica.records[0].endpoints===1232 &&
        replica.records[1].reservationRetained && replica.records[1].publicationAbsent &&
        !replica.canonicalAdmissionRequested && !replica.pixInsightStarted,"REPLICA_LINK");
    return {schema:"BKL046_PHOTOMETRY_REVIEW_BINDINGS_V1",visits,verifiedStars:allStars.size,
        expectedMagnitudes:2*allStars.size,comparisonMode:"numericParityOnIdenticalInputs",
        nativeLaunchAllowed:false,canonicalAdmissionRequested:false,scientificClosures:0,
        remaining:["SCM_ADMIN_WITNESS","NATIVE_WINDOW_BROKER","INDEPENDENT_ARB_AND_RQ","CANONICAL_R4_ADMISSION"]};
}

const [folder,target,mode]=process.argv.slice(2);
const index=JSON.parse(fs.readFileSync(path.join(folder,"fonti.json")));
const parts={};
for(const [key,{local,sha256}] of Object.entries(index)){
    const raw=fs.readFileSync(path.join(folder,local));
    need(hash(raw)===sha256,"DOCUMENT_PIN:"+key);
    parts[key]=local.endsWith(".json") ? JSON.parse(raw) : raw;
}
parts.inputsSha256=index.inputs.sha256;
const record=bind(parts);
const raw=Buffer.from(JSON.stringify(record,null,2)+"\n","utf8");
if(mode==="--verify"){
    need(fs.readFileSync(target).equals(raw),"REVIEW_BINDINGS_CHANGED");
}else{
    need(mode===undefined,"ARGS");
    fs.writeFileSync(target,raw,{flag:"wx"});
}
const wrongEncoding=structuredClone(parts.encoding);
wrongEncoding.visits[record.visits[0].key].mskimg.fitsSha256="0".repeat(64);
assert.throws(()=>bind({...parts,encoding:wrongEncoding}),/FITS_ENCODING_JOIN/);
const wrongPhotometry=structuredClone(parts.parameters);
const [f,v]=record.visits[0].key.split("/");
wrongPhotometry.visits[f][v].fwhmPixels*=2;
assert.throws(()=>bind({...parts,parameters:wrongPhotometry}),/PARAMETER_JOIN/);
const wrongScope=structuredClone(parts.replica);
wrongScope.canonicalAdmissionRequested=true;
assert.throws(()=>bind({...parts,replica:wrongScope}),/REPLICA_LINK/);
const wrongReference={...parts.reference};
delete wrongReference[Object.keys(wrongReference)[0]];
assert.throws(()=>bind({...parts,reference:wrongReference}),/REFERENCE_JOIN/);
const wrongPins=structuredClone(parts.pins);
wrongPins[0].table.entries.reverse();
assert.throws(()=>bind({...parts,pins:wrongPins}),/STAMP_JOIN/);
process.stdout.write(JSON.stringify({visits:record.visits.length,stars:record.verifiedStars,
    negativeCases:5,sha256:hash(raw),canonicalAdmissionRequested:false})+"\n");
