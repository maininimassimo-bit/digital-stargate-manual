"""Reconcile public ESO EMMI and WFI evidence for source 617 in NGC 1850."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "15c2355ca8b9deb73d83ea5d63a62eb8286eb162"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v53-20261205/conoscenza.json"


def pin(path, raw):
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return dict(path=path, gitBlob=blob, length=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def remote(path):
    item = json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPO}/contents/{path}?ref={HEAD}"], timeout=20))
    raw = base64.b64decode(item["content"])
    record = pin(path, raw)
    if (item["path"], item["size"], item["sha"]) != (path, record["length"], record["gitBlob"]):
        raise ValueError(f"{path}: GitHub readback differs")
    return record, json.loads(raw)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main():
    output = Path(sys.argv[1])
    prior_pin, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v52-20261205/conoscenza.json")
    matrix_pin, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v21-20261205/matrice.json")
    evidence = [prior_pin,matrix_pin]

    def read(prefix,name):
        record,data=remote(f"docs/project/{prefix}/{name}")
        evidence.append(record)
        return record,data

    _, original = read("bkl046-ngc1850-emmi-grezzi-eso-20261205","EMMI-originali-scaricati.json")
    direct_pin, direct = read("bkl046-ngc1850-emmi-registrazione-20261205","riscontro.json")
    _, recovered = read("bkl046-ngc1850-emmi-maschere-20261205","riscontro-hotfly.json")
    _, masks = read("bkl046-ngc1850-emmi-maschere-20261205","riscontro-maschere.json")
    _, new_ast = read("bkl046-ngc1850-emmi-bande-dirette-20261205","riscontro-bande-astrometria.json")
    _, forced = read("bkl046-ngc1850-emmi-fotometria-forzata-20261205","riscontro.json")
    wfi = "bkl046-ngc1850-wfi-halpha-20261205"
    _, mosaic = read(wfi,"riscontro-geometria-wfi.json")
    l7pin,l7=read(wfi,"riscontro-tracce-lmc7b.json")
    l4pin,l4=read(wfi,"riscontro-tracce-lmc4b.json")
    a1pin,a1=read(wfi,"riscontro-angolo-lmc4-prima.json")
    a2pin,a2=read(wfi,"riscontro-angolo-lmc4-seconda.json")
    _, trace=read(wfi,"riscontro-traccia-locale.json")
    _, curves=read(wfi,"riscontro-banda-halpha.json")

    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"]) == (7,25,19,0)
    good={frame["archiveId"] for frame in original["frames"] if "pixelBlockSha256" in frame}
    fixed={frame["archiveId"] for frame in recovered["frames"] if frame["pixelBlockIdentical"]}
    assert len(good)==9 and len(fixed)==2 and not good&fixed
    assert good|fixed=={frame["archiveId"] for frame in original["frames"]}
    assert len(masks["frames"])==3 and not masks["onSkyAlignmentEstablished"]
    counts=[len(r["heldOutMatches"]) for r in direct["directFrames"] if r["accepted"]]
    counts.extend(len(r["validation"]) for r in new_ast["frames"] if r.get("accepted"))
    assert counts==[43,45,45,50]
    assert len(forced["frames"])==4 and not any(r["passesAllDesigns"] for r in forced["frames"])
    control=[len(a["controls"]) for f in forced["frames"] for a in f["apertureDesigns"]]
    assert set(control)=={14}
    assert not forced["spectrumExtracted"] and not forced["physicalFluxQualified"]
    assert len(mosaic["frames"])==4 and all(len(f["detectorChips"])==8 and not f["skyWcsInAnyScienceHdu"] for f in mosaic["frames"])
    matched_plates={r["archiveId"]:p["sha256"] for p,r in ((l7pin,l7),(l4pin,l4),(a1pin,a1),(a2pin,a2))
                    if r["registration"]["status"]=="TRACE_CENTER_PLATE_MATCH"}
    assert len(matched_plates)==4 and matched_plates=={row["id"]:row["plateSha256"] for row in trace["poses"]}
    ranks=[float(m["upperTailRank"]) for row in trace["poses"] for m in row["measurements"]]
    assert len(ranks)==24 and min(ranks)>.05 and not trace["independentSpectrumQualified"]
    resolution=curves["wfiR50Commissioning"]
    assert resolution["resolutionNm"] > max(resolution["haToNiiSeparationNm"])
    assert not curves["spectrumQualified"] and not knowledge["BKL051"]["canonicalAdmission"]
    assert knowledge["establishedScientificClosuresByTheseRecords"]==0

    knowledge["BKL046"]["ngc1850Source617IndependentReference"] = dict(
        gaiaId="4661271076597871488",emmiHistoricalFramesVerified=len(good|fixed),
        directEmmiImagesRegistered=len(counts),emmiHeldOutValidationCounts=counts,
        onSkySlitletAssignmentVerified=False,emmiForcedPhotometryControls=min(control),
        emmiForcedPhotometryPassed=False,wfiFramesRegistered=len(matched_plates),
        wfiForcedTraceDesigns=len(ranks),wfiMinimumEmpiricalUpperTailRank=min(ranks),
        wfiReferenceResolutionNm=resolution["resolutionNm"],haToNiiSeparationNm=resolution["haToNiiSeparationNm"],
        independentSpectrumQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V53",inputHeadCommit=HEAD,evidence=evidence)
    raw=encoded(knowledge)
    with output.open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main()
