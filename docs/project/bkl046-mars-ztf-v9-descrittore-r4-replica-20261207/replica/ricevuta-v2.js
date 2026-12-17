function ztfCanonical(value) {
    return JSON.stringify(Object.fromEntries(Object.keys(value).sort().map(key => [key,value[key]])));
}

function bindZtfOrionPublication(binding, endpoints) {
    const scope = Object.freeze({...binding});
    let used = false;
    return function requestPublication(artifacts) {
        if (used) throw new Error("ZTF_ORION_PUBLICATION_REPLAY");
        used = true;
        const hash = /^[a-f0-9]{64}$/;
        for (const role of ["baseline","model","treatment","gaia"]) {
            const pin = artifacts[role];
            if (!pin || !hash.test(pin.sha256) || !Number.isSafeInteger(pin.byteLength) ||
                pin.byteLength <= 0 || pin.byteLength > (role==="gaia"?8192:80*1024*1024))
                throw new Error("ZTF_ORION_ARTIFACT_PIN");
        }
        const treatment = Object.freeze({...artifacts.treatment});
        const claim = ztfCanonical({...scope, schema:"BKL046_ZTF_ORION_TREATMENT_CLAIM_V2",
            baselineSha256:artifacts.baseline.sha256, baselineBytes:artifacts.baseline.byteLength,
            modelSha256:artifacts.model.sha256, modelBytes:artifacts.model.byteLength,
            treatmentSha256:treatment.sha256, treatmentBytes:treatment.byteLength,
            gaiaSha256:artifacts.gaia.sha256, gaiaBytes:artifacts.gaia.byteLength});
        endpoints.send(claim);
        return function accept(proofRaw) {
            if (accept.used) throw new Error("ZTF_ORION_PROOF_REPLAY");
            accept.used = true;
            const proof = JSON.parse(proofRaw);
            const expected = ztfCanonical({...scope, schema:"BKL046_ZTF_ORION_TREATMENT_PROOF_V2",
                claimSha256:endpoints.sha256(claim), treatmentSha256:treatment.sha256,
                treatmentBytes:treatment.byteLength, comparedPixels:9461760, wcsSamples:1089});
            if (proofRaw !== expected || proof.schema !== "BKL046_ZTF_ORION_TREATMENT_PROOF_V2")
                throw new Error("ZTF_ORION_PROOF_DIFFERS");
            return ztfCanonical({...scope, schema:"BKL046_ZTF_ORION_TREATMENT_PROOF_READ_V2",
                proofSha256:endpoints.sha256(proofRaw), treatmentSha256:treatment.sha256});
        };
    };
}


module.exports={bindZtfOrionPublication};
