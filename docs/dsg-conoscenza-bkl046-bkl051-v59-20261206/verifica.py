"""Bind the STIS–DeMCELS tests and public replay to the open criteria."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "0af03877e56933711242e3641ff9ff90b91ed07e"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v59-20261206/conoscenza.json"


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


PROJECT="bkl046-demcels-nebulose-censimento-stis-20261205"


def main(directory):
    prior, matrix=remote("docs/project/bkl046-matrice-chiusura-riscontri-v22-20261205/matrice.json")
    ks=remote("docs/dsg-conoscenza-bkl046-bkl051-v58-20261205/conoscenza.json")
    knowledge_record, knowledge=ks
    references=[prior,knowledge_record]

    def project(path,name="riscontro.json"):
        rec,data=remote(f"docs/project/{path}/{name}")
        references.append(rec)
        return rec,data

    census, found=project(PROJECT)
    returns, candidates=project(PROJECT,"riferimenti-2d-v2.json")
    inputs, composites=project(PROJECT,"compositi.json")
    compare, transfer=project(PROJECT,"trasferimento-righe.json")
    response, weighted=project(PROJECT,"righe-pesate.json")
    coverage, actual=project(PROJECT,"supporto.json")
    replay_record, replay=project("bkl046-demcels-nebulose-riproduzione-pubblica-20261206")
    assert prior["sha256"]=="454f105c67e9516ea6eda2ce816673072045eb4697ec2326c966ab11c2abcaea"
    assert knowledge_record["sha256"]=="354bd37a6b08ac202354f236a3c2097ca0b7beb30fa9fc4810eea904a9dd0ed3"
    assert matrix["latestKnowledgeReconciliation"]==knowledge_record
    assert (len(matrix["families"]),len(matrix["openAxes"]),len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"],matrix["criteriaPromoted"])==(7,25,19,0,0)
    assert (knowledge["openFamilies"],knowledge["openAxes"],knowledge["openOwnerCriteria"])==(7,25,19)
    assert not knowledge["establishedScientificClosuresByTheseRecords"] and not knowledge["BKL051"]["canonicalAdmission"]
    assert composites["sourceInventorySha256"]==returns["sha256"] and candidates["pins"]["census"]==census["sha256"]
    assert found["g750mTargets"]==29 and len(found["targetsWithSameTilePair"])==13
    assert composites["candidateComposites"]==0 and composites["totalDistinctConstituentRoots"]==22
    assert all(not row["candidates"] for row in candidates["rows"])
    assert not candidates["referenceQualified"] and not transfer["measureAbsolutePsf"] and not weighted["absolutePsfQualified"]
    assert transfer["pins"]["righe-pesate.json"]==response["sha256"]
    assert len(actual["rows"])==18 and sum(row["allFiniteAndNonconstant"] for row in actual["rows"])==14
    assert len(replay["githubFiles"])==24 and len(replay["exactReportReplays"])==9
    assert len([r for r in replay["publicInputs"] if "source" in r])==34
    assert not replay["usedExistingLocalScientificData"] and not replay["twoDimensionalPsfQualified"]
    replay_hashes={r["report"]:r["sha256"] for r in replay["exactReportReplays"]}
    for expected in (inputs, compare, response, coverage):
        assert replay_hashes[expected["path"].split("/")[-1]]==expected["sha256"]

    ranges={}
    for target in ("SMP27","SMP30"):
        for mode in ("HalphaOnly","filter_air"):
            rows=[r for r in transfer["cases"] if r["target"]==target and r["mode"]==mode]
            assert len(rows)==8
            w=[r["local"]["widthArcsec"] for r in rows]
            a=[r["local"]["wingRmsFraction"] for r in rows]
            b=[r["fromOtherObject"]["wingRmsFraction"] for r in rows]
            ranges.setdefault(target,{})[mode]=dict(widthArcsec=[min(w),max(w)],
                localWingRms=[min(a),max(a)],transferredWingRms=[min(b),max(b)],
                transferredWorsenedWingCount=sum(i>j for i,j in zip(b,a,strict=True)))
    assert ranges["SMP30"]["filter_air"]["transferredWorsenedWingCount"]==8
    knowledge["BKL046"]["demcelsIndependentNebulaeComparison"]=dict(
        archiveStisTargets=29,associatedDeMcelsTargets=13,pixelSupportVerifiedProducts=14,
        geometricCandidatesChecked=18,differentialComparisons=ranges,
        publicReplayReports=9,publicDataAndCalibrationInputs=34,
        wfpc2CompositeAncestors=22,independent2dRedLineReferenceQualified=False,
        absolutePsfQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V59",inputHeadCommit=HEAD,evidence=references)
    knowledge_bytes=encoded(knowledge)
    audits=[
        dict(axis="PSF_PIXEL/3",reviewedEvidence=[coverage,compare,replay_record],
             measuredDomain="Proiezioni STIS confrontate con DeMCELS per nebulose LMC distinte; controllo reciproco su LMC_c35_T16.",
             supported="La miscela riduce il divario dei kernel. Il kernel trasferito verso SMP30 peggiora ancora le ali negli otto confronti. Nove rapporti sono stati riprodotti da download pubblici.",
             remaining="Misurare una PSF bidimensionale usando una sorgente di riferimento indipendente e verificare la trasferibilità fuori campione."),
        dict(axis="FILTER_COLOR/4",reviewedEvidence=[response,inputs,returns],
             measuredDomain="Finestre STIS Hα e [N II] di SMP19 e SMP30; proiezione nominale attraverso N662.",
             supported="Il kernel differenziale varia di 0,10–0,12 arcsec per SMP30 e al più 0,02 per SMP19. Le sei immagini composite non contengono ingressi in banda stretta rossa.",
             remaining="Validare la risposta spettrale e la separazione delle righe, quindi verificare gli effetti a due dimensioni su un riferimento con copertura effettiva.")
    ]
    open_ids={r["id"] for r in matrix["openAxes"] if r["open"]}
    for row in audits:
        axis=row["axis"]
        assert axis in open_ids
        family,=[f for f in matrix["families"] if f["family"]==axis.split("/")[0]]
        assert family["state"]=="OPEN"
        family["reviewedEvidence"].extend(p for p in row["reviewedEvidence"] if p not in family["reviewedEvidence"])
    matrix["evidenceByAxis"].extend(audits)
    matrix.update(schema="BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261206_V23",
                  githubReadBackTip=HEAD,previousClosureMatrix=prior,
                  latestKnowledgeReconciliation=pin(KNOWLEDGE,knowledge_bytes),
                  stisDeMcelsPublicReplay=replay_record)
    directory.mkdir()
    for name,value in (("conoscenza.json",knowledge_bytes),("matrice.json",encoded(matrix))):
        with (directory/name).open("xb") as file:
            file.write(value)
        print(name,hashlib.sha256(value).hexdigest())


if __name__=="__main__":
    main(Path(sys.argv[1]))
