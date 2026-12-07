"use strict";

function verifyZtfSpfcReadback(plan,receipt){
    const hex=/^[a-f0-9]{64}$/;
    const ntfs=/^ntfs:[a-f0-9]{16}:[a-f0-9]{32}$/;
    const proof=receipt.dnProof, profiles=receipt.spectralProof;
    const maxArcsec=plan.orientationPolicy.maxArcsec;
    return proof && proof.schema==="BKL046_ZTF_SPFC_DN_V1" && proof.field===plan.field &&
        proof.fitsSha256===plan.inputFitsSha256 &&
        proof.xisfSha256===receipt.baseline.sha256 && receipt.xisfSha256===receipt.baseline.sha256 &&
        receipt.verifiedProperties===7 && proof.pixelCount===9461760 &&
        Number.isSafeInteger(proof.covered) && proof.covered>0 && proof.covered<proof.pixelCount &&
        proof.masked===proof.pixelCount-proof.covered && proof.wcsSamples===1089 &&
        Number.isFinite(proof.maxArcsec) && proof.maxArcsec>=0 && proof.maxArcsec<=maxArcsec &&
        Array.isArray(profiles) && profiles.length===2 &&
        profiles[0].objectId!==profiles[1].objectId &&
        profiles.every((row,index)=>row.field===plan.field && row.phase===["before","after"][index] &&
            hex.test(row.sha256) && ntfs.test(row.objectId) &&
            Number.isSafeInteger(row.byteLength) && row.byteLength>0);
}