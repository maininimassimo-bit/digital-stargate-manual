"""Reconcile measured capacity of the installed BKL-051 F06 subject."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = "maininimassimo-bit/digital-stargate-manual"
HEAD = "323a9ac725d3bc1e7064821a7802a53bc6d51a8f"
KNOWLEDGE = "docs/dsg-conoscenza-bkl046-bkl051-v51-20261205/conoscenza.json"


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
    directory = Path(sys.argv[1])
    prior, knowledge = remote("docs/dsg-conoscenza-bkl046-bkl051-v50-20261205/conoscenza.json")
    matrix, review = remote("docs/project/bkl046-matrice-chiusura-riscontri-v21-20261205/matrice.json")
    compressed, release = remote("docs/project/bkl051-f06-capacita-dopo-compressione-20261205/compressione-immagine-riscontro.json")
    stage, space = remote("docs/project/bkl051-f06-capacita-dopo-compressione-20261205/riscontro-candidata.json")
    envelope, limits = remote("docs/project/bkl051-f06-perimetro-capacita-candidata-20261205/riscontro.json")
    locations, disks = remote("docs/project/bkl051-f06-percorsi-temporanei-20261205/riscontro.json")
    observer, fixture = remote("docs/project/bkl051-f06-monitor-capacita-collaudo-20261205/riscontro.json")
    assert (len(review["families"]),len(review["openAxes"]),len(review["openOwnerCriteria"]),
            review["scientificClosures"]) == (7,25,19,0)
    assert limits["subjectSha256"]==disks["subjectSha256"]==knowledge["BKL051"]["qtTechnicalSubject"]
    assert space["compressionReceiptSha256"]==compressed["sha256"]
    assert release["flatMinimumSatisfied"] and release["filesRemoved"]==0 and release["identityAndTimesRetained"]
    assert space["originalAclVerified"] and space["sourceStreamsVerified"] and space["marginBytes"]>0
    assert (space["observedFreeBytes"]==limits["freeBytesFromBoundOutput"]==disks["volumeFreeBytes"]["o"]
            and space["minimumFlatBytes"]==limits["flatEstimateBytes"])
    assert limits["remainingAfterFlatEstimateAndGraphPayloadBytes"]==(
        space["marginBytes"]-limits["graphicPayloadBytes"])
    assert not limits["transportLogsHaveTotalBoundInInspectedCode"] and not disks["actualNativeScratchMeasured"]
    assert disks["observedPixInsightUserSwapDrive"]=="C:" and disks["candidateOutputDrive"]=="O:"
    assert fixture["logicalFixtureSamples"]==[0,8388608,8388608,0] and not fixture["liveF06ProcessObserved"]
    assert not knowledge["BKL051"]["canonicalAdmission"] and knowledge["establishedScientificClosuresByTheseRecords"]==0
    knowledge["BKL051"]["candidateStageStorageObservation"]=dict(
        operation=space["operationRef"],drive=space["stageDrive"],observedFreeBytes=space["observedFreeBytes"],
        estimatedMinimumBytes=space["minimumFlatBytes"],estimateSatisfied=True,
        boundedGraphicsPayloadBytes=limits["graphicPayloadBytes"],
        remainingAfterFlatEstimateAndGraphPayloadBytes=limits["remainingAfterFlatEstimateAndGraphPayloadBytes"],
        nativeScratchIncluded=False,nativeScratchMeasured=False,
        wholeTransportLogBoundVerified=False,openFileAllocationObserverCollaudedWithFixture=True)
    knowledge["BKL051"]["temporaryStorageConfiguration"]=dict(
        observedUserTempDrive=disks["observedDsgSetupTempAndTmpDrive"],
        configuredSwapDrive=disks["observedPixInsightUserSwapDrive"],
        observedFreeBytes=disks["volumeFreeBytes"]["c"],
        activeF06ProcessEnvironmentVerified=False)
    knowledge["BKL051"]["volumeRecovery"]=dict(
        bytesReclaimed=release["reclaimedAllocationBytes"],archivalImageCompressed=True,
        sameDigestAsArchivedCopy=True,filesRemoved=0,originalAclVerified=True)
    knowledge.update(schema="DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V51",inputHeadCommit=HEAD,
        evidence=[prior,matrix,compressed,stage,envelope,locations,observer])
    raw=encoded(knowledge)
    with directory.open("xb") as out:
        out.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__=="__main__":
    main()