"""Reconcile the source-weighted comparison with the published residual ledger."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

root=Path(__file__).resolve().parent
previous=Path("O:/BKL046-Drizzle-fascicolo-console-v3")
name="BKL046-WFC3-centroidi-dipendenza-sorgenti-v1.zip"
mirror=Path("U:/coordinatore-r4-bkl046")/name

def digest(raw):
    return sha256(raw).hexdigest()

def record(filename,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (root/filename).open("xb") as stream:
        stream.write(raw)
    assert (root/filename).read_bytes()==raw
    return digest(raw)

def main():
    packet=(root/name).read_bytes()
    assert packet==mirror.read_bytes() and digest(packet)=="3134a8c7ce8aad56932a8ae877f369d774866d807ca63f404e28d95a3d30e9a6"
    raw=(root/"riepilogo.json").read_bytes()
    assert digest(raw)=="64d0d0587cb65a33d97f8d7868b6fb2c2d893e61cbd8e296815448bcff5936d5"
    with TemporaryDirectory() as scratch, ZipFile(mirror) as archive:
        base=Path(scratch)
        for leaf in archive.namelist():
            target=base/leaf
            assert target.resolve().is_relative_to(base.resolve())
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(archive.read(leaf))
        subprocess.run([sys.executable,"-I","-B","-S",str(base/"misura.py"),str(base/"roundtrip.json")],
                       check=True,timeout=20,capture_output=True)
        assert (base/"roundtrip.json").read_bytes()==raw

    report=json.loads(raw)
    assert report["scientificClosures"]==report["nativeExecutions"]==0
    base_knowledge=(previous/"conoscenza-v225.json").read_bytes()
    base_ledger=(previous/"rendiconto-v225.json").read_bytes()
    ledger=json.loads(base_ledger)
    assert digest(base_knowledge)==ledger["knowledgeSha256"]
    assert len(ledger["axes"])==25 and all(axis["open"] for axis in ledger["axes"])
    assert len(ledger["ownerCriteria"])==19
    cohorts={}
    for label, cohort in report["campaigns"].items():
        cohorts[label]={}
        for state, pairs in cohort["strata"].items():
            row=pairs["fixed7_minus_fixed5"]
            cohorts[label][state] = None if row is None else dict(
                distinctGaiaSources=row["sources"], pairedOccurrences=row["occurrences"],
                meanDifferencePixels=row["sourceWeighted"]["radialDeltaPixels"],
                omitExposureSensitivity={key:(value["deltas"]["radialDeltaPixels"] if value["deltas"] else None)
                                         for key,value in row["omitOneTargetExposure"].items()})
    assert cohorts["LMC-2009-2026"]["PASS"] is None
    assert len(cohorts)==3 and sum(len(c["cells"]) for c in report["campaigns"].values())==56
    pins=record("evidence.json",dict(schema="BKL046_WFC3_SOURCE_SENSITIVITY_EVIDENCE_V1",
        archiveSha256=digest(packet), reportSha256=digest(raw), standaloneArchiveReplayed=True,
        cohorts=cohorts, visitLevelUncertaintyMeasured=False, scientificClosures=0))
    axes=("PSF_PIXEL/2","CFA_DITHER_DRIZZLE/2")
    knowledge_pin=record("conoscenza-v226.json",dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V226",baseVersion=json.loads(base_knowledge)["baseVersion"],
        parentSha256=digest(base_knowledge),evidenceSha256=pins,relatedAxes=axes,
        pixelPhaseResponseMeasured=False, cfaPipelineMeasured=False, absoluteAstrometryMeasured=False,
        scientificClosures=0,finalKnowledgeAccepted=False))
    for axis in ledger["axes"]:
        if axis["id"] in axes:
            axis["additionalEvidenceV226"]=pins
            axis["scopeV226"]="Shared-source and target-exposure sensitivity on fixed monochromatic WFC3 comparisons."
            axis["nextScientificStepV226"]="Extend to independent visits and geometries under frozen source support and selection; qualify applicable native estimands separately."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V226_ADDENDUM",
                  previousLedgerSha256=digest(base_ledger),knowledgeSha256=knowledge_pin)
    record("rendiconto-v226.json",ledger)
    print(json.dumps(dict(evidenceSha256=pins,knowledgeSha256=knowledge_pin,archiveSha256=digest(packet))))

if __name__=="__main__":
    main()
