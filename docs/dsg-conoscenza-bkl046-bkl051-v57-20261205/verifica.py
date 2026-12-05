"""Reconcile independent HST and MUSE evidence for source 617 in NGC 1850."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "38407420334d44b8b3c158879b6fa5b2e2d40b21"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v57-20261205/conoscenza.json"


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


def range_of(values):
    return [min(values), max(values)]


def main():
    previous, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v56-20261205/conoscenza.json")
    evidence = [previous]

    def project(folder, name="riscontro.json"):
        rec, data = remote(f"docs/project/{folder}/{name}")
        evidence.append(rec)
        return rec, data

    base, geometry = project("bkl046-ngc1850-hst-g280-617-20261205")
    _, orders = project("bkl046-ngc1850-hst-g280-617-20261205", "sovrapposizioni-v1.json")
    _, profiles = project("bkl046-ngc1850-muse-hbeta-profili-617-20261205")
    _, projection = project("bkl046-ngc1850-hbeta-muse-hst-proiezione-20261205")
    separated, _ = project("bkl046-ngc1850-muse-hbeta-separazione-hst-20261205")
    _, deprojection = project("bkl046-ngc1850-muse-hbeta-separazione-hst-20261205", "proiezione.json")
    _, narrow = project("bkl046-ngc1850-muse-hbeta-residuo-stretto-20261205", "riscontro-compatto.json")
    assert orders["inputPins"]["riscontro.json"] == base["sha256"]
    assert deprojection["deblendReportSha256"] == separated["sha256"]
    assert (knowledge["openFamilies"], knowledge["openAxes"], knowledge["openOwnerCriteria"]) == (7, 25, 19)
    assert knowledge["establishedScientificClosuresByTheseRecords"] == 0
    assert not knowledge["BKL051"]["canonicalAdmission"]
    target = knowledge["BKL046"]["ngc1850Source617IndependentReference"]
    source = str(target["gaiaId"])
    assert source == "4661271076597871488"
    assert not any((geometry["independentSpectrumQualified"], orders["spectrumQualified"],
                    profiles["independentSpectrumQualified"], projection["independentSpectrumQualified"],
                    narrow["independentLineFluxMeasured"], deprojection["independentLineFluxMeasured"]))
    nbeta = orders["windows"]["Hbeta"]
    nalpha = orders["windows"]["Halpha"]
    assert nbeta["coreDqCounts"] == {"0":6,"256":9} and nalpha["coreDqCounts"] == {"0":15}
    assert [r["order"] for r in nbeta["traces"]] == ["+1","-2","+2"]
    assert len(nalpha["traces"]) == 2

    windows = {}
    for role in ("earlier", "later"):
        narrow_target = [row["signedNarrowResidualAngstrom"] for row in narrow["cases"]
                         if row["sourceId"] == source and row["role"] == role and row["status"] == "MEASURED"]
        projected = [row["projectedContrast"] for row in projection["cases"]
                     if row["sourceId"] == source and row["role"] == role and row["profileScope"] == "fullSodaBand"]
        assert len(narrow_target) == 504 and max(narrow_target) < 0 and max(projected) < 0
        registration, = [row["registration"] for row in profiles["results"] if row["role"] == role]
        assert registration["accepted"]
        windows[role] = dict(narrowResidualCount=len(narrow_target), positiveNarrowResiduals=0,
                             narrowResidualRangeAngstrom=range_of(narrow_target),
                             projectedHstF487NContrastRange=range_of(projected),
                             heldOutRegistrationMatches=registration["heldOutMatches"],
                             heldOutMedianArcsec=registration["heldOutMedianPixel"]*registration["scaleArcsecPerPixel"])

    target["hstGrismAndMuseHbeta"] = dict(
        grism=dict(exposure="ibch01vhq_flt.fits", hBetaSaturatedCorePixels=9, corePixels=15,
                   hBetaOverlappingTraces=len(nbeta["traces"]), hAlphaOverlappingTraces=len(nalpha["traces"]),
                   hBetaNearestTracePixels=nbeta["traces"][0]["distancePixel"], independentSpectrumQualified=False),
        muse=windows, maxDeblendingShiftFraction=max(abs(row["change"]) for row in deprojection["scenarios"]),
        calibratedBalmerLineFluxQualified=False, variabilityQualified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V57", inputHeadCommit=HEAD, evidence=evidence)
    raw = encoded(knowledge)
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
