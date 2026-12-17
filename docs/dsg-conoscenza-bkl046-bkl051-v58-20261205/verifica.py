"""Reconcile MUSE sensitivity and the BKL-051 F06 readiness inventory."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "c1680248bbc7fbb1053d60a67d6ed1bb5e5afa3b"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v58-20261205/conoscenza.json"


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


EXPECTED = {
    "docs/dsg-conoscenza-bkl046-bkl051-v57-20261205/conoscenza.json":
        "5dc8736fbc51def10bf49b142688c999fef7b8defff1fa99f2d47e5c742b3d64",
    "docs/project/bkl046-ngc1850-muse-hbeta-iniezione-617-20261205/riscontro.json":
        "d5924e58e8bef3b2ff5be6da4e2220bd03a0a1be4091a9bec980c832865a7112",
    "docs/project/bkl046-ngc1850-muse-hbeta-iniezione-cubi-617-20261205/riscontro-esteso.json":
        "97a641222d1d4e18208ea20055cd206092617aee0e6d6ea99776e61805db7106",
    "docs/project/bkl046-ngc1850-muse-hbeta-rumore-locale-617-20261205/riscontro.json":
        "f6d3a8526cb0ae3bb404d5a99c94f2cf2d717ae0b7c444cb790369b3728c952f",
    "docs/project/bkl051-f06-ingressi-abilitazione-20261205/riscontro.json":
        "d120337c75a33eb54490139d9353c262c8606a44ddebac9b7785e5350fbea565",
}


def main():
    evidence, items = [], []
    for path, digest in EXPECTED.items():
        record, value = remote(path)
        assert record["sha256"] == digest
        evidence.append(record)
        items.append(value)
    knowledge, injection, cube, noise, gate = items
    assert (knowledge["openFamilies"], knowledge["openAxes"], knowledge["openOwnerCriteria"]) == (7,25,19)
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    assert not any(row["lineFluxLimitQualified"] for row in (injection,cube,noise))
    assert not noise["fullSpatialSpectralCovarianceMeasured"]
    assert len(cube["results"]) == len(noise["rows"]) == 2
    assert gate["computer"] == "DSG-SHARED" and not gate["admissionRequested"]
    assert gate["activeReservation"]["id"] == "fe07f35f-ab77-430a-87b7-a529f2187768"
    assert not gate["activeReservation"]["releaseReceiptPresent"]
    assert len(gate["pixInsight"]) == 1 and not gate["physicalQhyPnP"]
    assert gate["commentScanCoversIssuesCommentsOnly"]
    assert all(not row["matchesForExactReservation"] and not row["matchesForTrustMarkers"]
               for row in gate["authorizationCommentScan"])

    profile_counts = {}
    for intensity in (0,0.5,0.75,1.0):
        rows = [r for r in injection["summaries"] if r["injectedEquivalentAngstrom"] == intensity]
        counts = [sum(r[key] for r in rows) for key in ("positive","models")]
        assert counts[1] == injection["baselineCasesReproduced"] == 1008
        profile_counts[str(intensity)] = counts
    assert list(profile_counts.values()) == [[0,1008],[717,1008],[987,1008],[1008,1008]]
    cube_counts, noise_ratios = {}, {}
    for data, noise_row in zip(cube["results"], noise["rows"], strict=True):
        role = data["role"]
        assert role == noise_row["role"]
        assert cube["cubePins"][role] == noise_row["inputSha256"]
        cube_counts[role] = {}
        for amplitude in (0,10000,30000,45000):
            rows = [r for r in data["cases"] if r["injectedIntegratedNativeUnits"] == amplitude
                    and r["templateFwhmAngstrom"] == 3.2 and r["templateCenterOffsetAngstrom"] == 0]
            assert len(rows)==16
            cube_counts[role][str(amplitude)] = [sum(r["residualAngstrom"]>0 for r in rows),len(rows)]
        ratios = [r["ratioRobustToFormal"] for cfg in noise_row["configurations"] for r in cfg["pseudoLines"]]
        noise_ratios[role] = [min(ratios),max(ratios)]
    assert cube_counts["earlier"]["30000"] == [11,16] and cube_counts["later"]["30000"] == [16,16]
    assert all(row["45000"] == [16,16] for row in cube_counts.values())

    knowledge["BKL046"]["ngc1850Source617IndependentReference"]["museHbetaSensitivity"] = dict(
        profileCountsPositiveAndTotal=profile_counts,cubeCountsPositiveAndTotal=cube_counts,
        cubeCountUnits="Integrated multiples of 1e-20 erg s^-1 cm^-2",
        cubeCountsForMatchedSpectralTemplate=True,sidebandDispersionRelativeToDiagonalStat=noise_ratios,
        lineFluxLimitQualified=False,variabilityQualified=False)
    knowledge["BKL051"]["nativeReadinessReadback"] = dict(activeOtherReservation=gate["activeReservation"]["id"],
        releaseReceiptPresent=False,pixInsightCount=len(gate["pixInsight"]),presentQhyPnpCount=0,
        checkedGeneralCommentPrs=[r["pr"] for r in gate["authorizationCommentScan"]],
        potentialAuthorizationSearchScope="General comments on the stated PRs only",
        admissionRequested=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V58",inputHeadCommit=HEAD,evidence=evidence)
    raw=encoded(knowledge)
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main()
