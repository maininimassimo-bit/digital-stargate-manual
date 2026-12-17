import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile


SUBJECT_SHA256 = "ca6ac2dba26e90704bd583d1073744079b9e889a4fc95cc38895d702cab815d1"
RELEASE_MAX_ASSETS = 1000
RELEASE_FILE_LIMIT = 2 * 1024**3


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def volume_test(root, total_bytes):
    stat = shutil.disk_usage(root)
    result = dict(freeBytes=stat.free, transportFits=stat.free >= total_bytes,
                  freeAfterDownloadBytes=stat.free-total_bytes, writesProbe=False,
                  sameFileHardLink=False, knownProbeRemoved=False)
    folder = None
    original = alias = None
    payload = hashlib.sha256(b"BKL046 release readback storage probe").digest()*128
    try:
        folder = Path(tempfile.mkdtemp(prefix="bkl046-v600-probe-", dir=root))
        original = folder / "carrier.bin"
        alias = folder / "alias.bin"
        with original.open("xb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        result["writesProbe"] = digest(original) == hashlib.sha256(payload).hexdigest()
        os.link(original, alias)
        result["sameFileHardLink"] = (os.path.samestat(original.stat(),alias.stat())
                                      and digest(alias)==digest(original))
    except OSError as err:
        result.update(probeErrno=err.errno, probeWindowsError=getattr(err,"winerror",None))
    finally:
        if folder is not None:
            for path in (alias, original):
                if path is not None:
                    path.unlink(missing_ok=True)
            folder.rmdir()
            result["knownProbeRemoved"] = not folder.exists()
    return result


def main():
    transport, h_scratch, c_scratch, output = map(Path,sys.argv[1:])
    with ZipFile(transport) as z:
        subject = z.read("soggetto.json")
        if hashlib.sha256(subject).hexdigest() != SUBJECT_SHA256:
            raise ValueError("Unexpected release manifest")
        receipt = json.loads(z.read("esito.json"))
    manifest = json.loads(subject)
    assets = manifest["assets"]
    names = {x["name"] for x in assets}
    total = sum(x["bytes"] for x in assets)
    assert total == manifest["totalBytes"] == receipt["verifiedAssetBytes"]
    assert len(assets) == len(names) == manifest["assetCount"] == receipt["verifiedAssetCount"] == 81
    assert receipt["releaseSubjectSha256"] == SUBJECT_SHA256 and receipt["scope"] == "offline"
    assert receipt["logicalCorpusReconstructionVerified"] and receipt["knowledgeCapsuleRecovered"]
    assert not receipt["githubReadbackAndReplayVerified"] and not receipt["scientificCompletionVerified"]
    maximum = max(x["bytes"] for x in assets)
    c = volume_test(c_scratch,total)
    h = volume_test(h_scratch,total)
    data = dict(schema="BKL046_V600_READBACK_STORAGE_PREFLIGHT_V1",
                subjectSha256=SUBJECT_SHA256, assetCount=len(assets), totalBytes=total,
                largestAssetBytes=maximum, assetCountWithinLimit=len(assets)<=RELEASE_MAX_ASSETS,
                largestAssetBelowLimit=maximum<RELEASE_FILE_LIMIT, logicalObjectsOffline=receipt["verifiedObjects"],
                logicalAliasesOffline=receipt["verifiedLogicalAliases"],
                volumeC=c, volumeH=h, volumeO=dict(freeBytes=shutil.disk_usage("O:\\").free),
                githubUploadPerformed=False, githubReadbackPerformed=False,
                scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
