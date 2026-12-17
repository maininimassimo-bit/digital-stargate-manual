from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

root, mirror = map(Path,sys.argv[1:])
disk=Path("O:/")
prior=disk/"BKL046-WFC3-centroidi-dipendenza-sorgenti-v1"
rows={
    "layout-v4":("BKL046-Drizzle-pacchetto-testimone-v4/build-a/launcher-candidate.zip",
        "BKL046-Drizzle-launcher-candidate-testimone-v4.zip",
        "8c28c56066c02b92697d34bf599b9a6351b921024f29f62998324ed091cb9e8c",
        "BKL046-Drizzle-pacchetto-testimone-v4/riscontro.json",
        "207ba00465c3d0c6a7ee791224bbc320ae764880e90f323da256f280d2cba4d6"),
    "eight-arm-custody":("BKL046-Drizzle-custodia-fase-B-v1.zip","BKL046-Drizzle-custodia-fase-B-v1.zip",
        "0e2618671a496b9ea14444b0cd1ad615a58ef1429fb21d5b5ae0313b40cbc6d0",
        "BKL046-Drizzle-custodia-fase-B-v1/riscontro.json",
        "405f307f8729f2167887195f2a8a1636c3cca4bd7970f3d24c521d241cf60c83"),
    "numeric-separation":("BKL046-Drizzle-fase-B-margini-v1/BKL046-Drizzle-fase-B-margini-v1.zip",
        "BKL046-Drizzle-fase-B-margini-v1.zip","ad75e5b6cc78bd370180b24e3016e2a874d6294f3658aa71faa1ac94c4023d1a",
        "BKL046-Drizzle-fase-B-margini-v1/riscontro.json",
        "b228e2a6bda6d27ac491bc8eed314840653f67e4e46c24b1b12701b58350a368"),
    "plane-reconciliation":("BKL046-Drizzle-oracolo-piani-v1.zip","BKL046-Drizzle-oracolo-piani-v1.zip",
        "992f6ff6ae0ca8cb47ba98c003e8a00fba27d4fb0ca8acdc9e5e98dc32694766",
        "BKL046-Drizzle-oracolo-piani-v1/esito.json",
        "e98af1d0a30fb7680f674eee82024251a37e30808fe322ee6dfb8a09e0ac0d2c"),
    "isolated-r4-release":("BKL046-Drizzle-riconciliazione-R4-v1/BKL046-Drizzle-riconciliazione-R4-v1.zip",
        "BKL046-Drizzle-riconciliazione-R4-v1.zip","c6bf0a35d593ed2d0baae29532ea721b869a57c9f8ccba8c429bed2c9c514fcc",
        "BKL046-Drizzle-riconciliazione-R4-v1/esito.json",
        "6b2cbbf26a0fc16cfc6cd4671e339bdf40867a0a0b9770902f4b77f5332e3f9b"),
}

def h(raw): return sha256(raw).hexdigest()

def write(name,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()
    with (root/name).open("xb") as stream:
        stream.write(raw)
    return h(raw)

def main():
    files={}
    items={}
    reports={}
    for key,(source,mirror_name,archive_pin,report,report_pin) in rows.items():
        exact=(disk/source).read_bytes()
        raw=(disk/report).read_bytes()
        assert h(exact)==archive_pin and exact==(mirror/mirror_name).read_bytes()
        assert h(raw)==report_pin
        files[f"archives/{key}.zip"]=exact
        files[f"results/{key}.json"]=raw
        items[key]=dict(archive=f"archives/{key}.zip",archiveSha256=archive_pin,
                        result=f"results/{key}.json",resultSha256=report_pin)
        reports[key]=json.loads(raw)
    a=reports["layout-v4"]
    assert a["realWitness"] and a["normalExit"] and not a["actualComputerUse"] and not a["reviewsApproved"]
    assert reports["eight-arm-custody"]["protectedFiles"]==21 and reports["eight-arm-custody"]["armedInputs"]==8
    assert reports["numeric-separation"]["baselineOutputWordsMatched"]==96
    assert reports["plane-reconciliation"]["outcomes"]["retained"]=="RETAINED_THROUGH_OBSERVABLE"
    assert len(reports["isolated-r4-release"]["negativeCases"])==9 and not reports["isolated-r4-release"]["canonicalRegistryAccessed"]
    assert all(report["scientificClosures"]==0 for report in reports.values())
    source_pin=write("evidence.json",dict(schema="BKL046_DRIZZLE_LAYOUT_V4_AND_PHASE_B_EVIDENCE_V1",
        subjectSha256=a["subjectSha256"],items=items,actualComputerUse=False,
        decoderQualified=False,reviewsApproved=False,admissionRequested=False,scientificClosures=0))
    know=(prior/"conoscenza-v226.json").read_bytes()
    ledger_raw=(prior/"rendiconto-v226.json").read_bytes()
    ledger=json.loads(ledger_raw)
    assert ledger["knowledgeSha256"]==h(know) and len(ledger["axes"])==25 and len(ledger["ownerCriteria"])==19
    axes=("CFA_DITHER_DRIZZLE/3","VERSION_BACKEND/2")
    knowledge_pin=write("conoscenza-v227.json",dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V227",
        parentSha256=h(know),baseVersion=json.loads(know)["baseVersion"],evidenceSha256=source_pin,axes=axes,
        finalKnowledgeAccepted=False,scientificClosures=0))
    for axis in ledger["axes"]:
        if axis["id"] in axes:
            axis["additionalEvidenceV227"]=source_pin
            axis["nextScientificStepV227"]="Qualify the live interactive provider and exact Phase A admission. Validate Phase B native decoder and arm outputs under its separately scoped approval."
    ledger.update(schema="BKL046_RESIDUAL_EVIDENCE_V227_ADDENDUM",previousLedgerSha256=h(ledger_raw),knowledgeSha256=knowledge_pin)
    write("rendiconto-v227.json",ledger)
    files.update({name:(root/name).read_bytes() for name in
        ("README.md","evidence.json","conoscenza-v227.json","rendiconto-v227.json","consolida.py")})
    zpath=root/(root.name+".zip")
    with ZipFile(zpath,"x",ZIP_DEFLATED) as z:
        for name,raw in files.items():
            z.writestr(name,raw)
    packet=zpath.read_bytes()
    with (mirror/zpath.name).open("xb") as stream:
        stream.write(packet)
    assert (mirror/zpath.name).read_bytes()==packet
    with ZipFile(mirror/zpath.name) as z:
        assert {name:z.read(name) for name in z.namelist()}==files
    print(h(packet))

if __name__=="__main__":
    main()
