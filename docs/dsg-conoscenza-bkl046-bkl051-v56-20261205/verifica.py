"""Reconcile public HST, SALT, ASCOM and v600 delivery evidence for source 617 in NGC 1850."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "13fbbb4fe3355dd2bb70e7d8d5ef160a33120655"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v56-20261205/conoscenza.json"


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
    previous, knowledge=remote("docs/dsg-conoscenza-bkl046-bkl051-v55-20261205/conoscenza.json")
    evidence=[previous]

    def project(folder,name):
        rec, data=remote(f"docs/project/{folder}/{name}")
        evidence.append(rec)
        return rec,data

    _,salt=project("bkl046-ngc1850-salt-archivio-617-20261205","analisi.json")
    _,hst=project("bkl046-ngc1850-hst-hbeta-617-20261205","misura.json")
    cont_pin,cont=project("bkl046-ngc1850-hst-continuo-balmer-20261205","riscontro-consolidato.json")
    _,corr=project("bkl046-ngc1850-hst-correzioni-balmer-20261205","riscontro.json")
    _,control=project("bkl046-ngc1850-hst-controlli-balmer-20261205","riscontro.json")
    _,v600=project("bkl046-v600-capacita-rilettura-20261205","riscontro.json")
    _,netfx=project("bkl051-f06-netfx3-manutenzione-20261205","riscontro.json")
    _,clr=project("bkl051-f06-ascom-clr2-fonte-20261205","riscontro.json")
    assert corr["apertureReportSha256"]==cont_pin["sha256"]
    assert len(cont["files"])==len(corr["corrections"])==12
    assert len(cont["contrasts"])==len(corr["contrasts"])==90
    assert not corr["calibratedLineFluxMeasured"] and not hst["betaLineFluxMeasured"]
    assert not salt["independentSpectrumQualified"] and salt["fitsScienceDataRead"]==0
    common=set(salt["hBetaUsingApproximateAirWavelength"]["archiveIds"]) & set(
        salt["hBetaUsingApproximateVacuumWavelength"]["archiveIds"])
    assert common=={"113404"}
    row,=[r for r in salt["fabryPerotRows"] if r["id"] in common]
    assert row["file"]=="P201301120117.fits"
    beta,=[x for x in hst["exposures"] if x["filter"]=="F487N"]
    measured=beta["measurements"][0]["nominal"]
    corrected=[r["excessFraction"] for r in corr["contrasts"] if r["band"]=="F487N"]
    assert len(corrected)==30 and max(corrected)<0
    stat,=[r for r in control["statistics"] if r["band"]=="F487N" and r["radiusPixel"]==5 and r["population"]=="wider"]
    assert stat["count"]==stat["negative"]==9 and stat["target"]<stat["minimum"]
    flags=[v600["githubReadbackPerformed"],v600["githubUploadPerformed"],netfx["installAttempted"],
           clr["cameraAcquisitionPerformed"],clr["actualComActivationVerified"],knowledge["BKL051"]["canonicalAdmission"]]
    assert not any(flags) and v600["volumeH"]["sameFileHardLink"]
    assert ctl_conservative(knowledge)
    knowledge["BKL046"]["ngc1850Source617IndependentReference"]["saltAndHstBalmer"] = dict(
        saltFabryPerotRecords=len(salt["fabryPerotRows"]),saltCandidateBothConventions=row["file"],
        saltScienceFitsRead=False,hstF487NNetElectrons=measured["netElectrons"],
        hstF487NDiagonalSNR=measured["snrDiagonal"],correctedF487NContrastRange=[min(corrected),max(corrected)],
        controlsWithNegativeFivePixelContrast=stat["negative"],controlMedianFivePixelContrast=stat["median"],
        scientificLineFluxQualified=False)
    knowledge["BKL046"]["v600ReadbackStorage"] = dict(assetCount=v600["assetCount"],
        plannedBytes=v600["totalBytes"],largestAssetBytes=v600["largestAssetBytes"],
        archiveVolumeHardLinkVerified=v600["volumeH"]["sameFileHardLink"],actualGitHubReadback=False)
    knowledge["BKL051"]["ascomNetFx3Prerequisites"] = dict(
        netFx3StateAtProbe=netfx["netFx3StateBefore"],netFx3InstallAttempted=False,
        connectorVariants=clr["qhyConnectorVariants"],clr2References=clr["qhySelectedReferences"],
        comActivationVerified=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V56",inputHeadCommit=HEAD,evidence=evidence)
    raw=encoded(knowledge)
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


def ctl_conservative(knowledge):
    return knowledge["establishedScientificClosuresByTheseRecords"]==0 and not knowledge["BKL051"]["canonicalAdmission"]


if __name__=="__main__":
    main()
