"""Reconcile published SMP27 and QHY695A evidence with the prior knowledge version."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "e24cf62350b2203a8da3b1b9c939236998e6be52"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v52-20261205/conoscenza.json"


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
    prior_pin, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v51-20261205/conoscenza.json")
    matrix_pin, matrix = remote("docs/project/bkl046-matrice-chiusura-riscontri-v21-20261205/matrice.json")
    psf = "docs/project/bkl046-smp27-psf-stelle-gaia-20261205/"
    psf_pin, sample = remote(psf + "riscontro.json")
    shape_pin, shape = remote(psf + "riscontro-provenienza-covarianza.json")
    kred_pin, kred = remote(psf + "riscontro-provenienza-kred.json")
    time_pin, duration = remote(psf + "riscontro-durate.json")
    qhy = "docs/project/bkl051-qhy695a-pacchetto-driver-20261205/"
    stable_pin, stable = remote(qhy + "riscontro-politica-driver-x64.json")
    beta_pin, beta = remote(qhy + "riscontro-qualifica-beta-pubblico.json")
    setup_pin, setup = remote(qhy + "riscontro-setupapi.json")
    inf_pin, inf = remote(qhy + "riscontro-infverif.json")
    usb_pin, usb = remote(qhy + "riscontro-iniziale.json")

    assert (len(matrix["families"]), len(matrix["openAxes"]), len(matrix["openOwnerCriteria"]),
            matrix["scientificClosures"]) == (7, 25, 19, 0)
    assert shape["previousResultSha256"] == duration["sourcePsfSha256"] == psf_pin["sha256"]
    assert kred["priorPsfEvidenceSha256"] == shape_pin["sha256"]
    assert shape["dateObsSameAsProductGenerationInBothTiles"]
    assert not shape["constituentExposureIdentitiesVerified"] and not kred["rawExposureOverlapDetermined"]
    assert all(not x["scientificClosure"] for x in (sample, shape, kred, duration))
    sample_ids = {row["gaiaId"] for row in sample["pairedBothWindows"]}
    assert sample_ids == {row["gaiaId"] for row in shape["cases"]} == {row["gaiaId"] for row in duration["results"]}
    differences = [delta for row in sample["pairedBothWindows"]
                   for delta in row["differenceT16MinusT05Arcsec"].values()]
    failed_shape = [row["gaiaId"] for row in shape["cases"] if all(
        not win["gaussianSmoothingCanMatchBothAxes"] for win in row["deltaT16MinusT05"].values())]
    assert len(sample_ids) == 3 and len(failed_shape) == 1 and len(differences) == 6 and all(d > 0 for d in differences)
    control = [row["delta800Minus30Arcsec"] for row in duration["results"]]
    assert len(control) == 3 and all(set(w) == {"8", "11"} for w in control)
    pos = sum(all(d > 0 for d in w.values()) for w in control)
    neg = sum(all(d < 0 for d in w.values()) for w in control)
    assert (pos,neg) == (2,1) and not duration["causalEffectOfDurationEstablished"]
    control_diff = [d for w in control for d in w.values()]
    assert [row["inputCcdFileCount"] for row in kred["tiles"]] == [8,17]

    candidates = {row["candidate"]: row for row in setup["results"]}
    assert candidates["beta"]["ok"] and not candidates["stable"]["ok"] and not candidates["betaAltered"]["ok"]
    assert candidates["beta"]["catalogSha"] == beta["catalogSha256"]
    assert candidates["beta"]["infSha"] == inf["infSha256"] and stable["catalogKernelPolicyExit"] != 0
    assert [row["exit"] for row in beta["tests"]] == [0,0,0,1]
    syntax_checks = {row["mode"]: row["exit"] for row in inf["infVerif"]}
    assert syntax_checks["/h"] == 0 and syntax_checks["/w"] != 0
    assert not any(x["installed"] for x in (beta, setup, inf)) and not stable["driverInstalled"]
    assert not usb["firmwareSeen"] and not usb["ioSeen"] and not beta["physicalDeviceObserved"]
    assert not knowledge["BKL051"]["canonicalAdmission"] and knowledge["establishedScientificClosuresByTheseRecords"] == 0

    knowledge["BKL046"]["smp27StellarPsfControl"] = dict(
        pairedStars=len(sample_ids), catalogSources=sample["catalogStars"], candidateStars=len(sample["fitted"]),
        t16MinusT05Arcsec=[min(differences), max(differences)], gaussianBothAxesFailedStars=len(failed_shape),
        ccdInputFileLineCounts=[8,17], rawExposureOverlapDetermined=False,
        durationComparisonSeconds=[30,800], t800MinusT030Arcsec=[min(control_diff),max(control_diff)],
        widerInBothWindows=pos, narrowerInBothWindows=neg, durationCausalityEstablished=False)
    knowledge["BKL051"]["qhy695aDriverQualification"] = dict(
        rejectedStableKernelPolicy=True, betaVersion="26.05.12.1051", betaInfAcceptedBySetupApi=True,
        stableAndAlteredInfRejectedBySetupApi=True, betaCoreKernelFilesVerified=True,
        betaCoInstallerInCatalog=False, infVerifWhqlPassed=True, infVerifWindowsDriverIsolationPassed=False,
        cameraFirmwarePhaseObserved=False, cameraIoPhaseObserved=False, driverInstalled=False)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V52", inputHeadCommit=HEAD,
        evidence=[prior_pin,matrix_pin,psf_pin,shape_pin,kred_pin,time_pin,stable_pin,beta_pin,setup_pin,inf_pin,usb_pin])
    raw = encoded(knowledge)
    with output.open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
