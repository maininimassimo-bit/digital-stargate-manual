"""Independently verify FITS identities and current tracked MARS headroom."""
from datetime import datetime, timezone
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import shutil
import stat
import sys

MODULE = Path("O:/BKL046-MARS-ZTF-V9-Capacita-Avvio-20261207/launcher/capacita_avvio.py")
CAPACITY_HASH = "fbcc1a32f939dad4b72d512de768913f102a83e2dd5210a501cc000d2b0ee48a"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def main(root, output):
    require(os.environ["COMPUTERNAME"].upper()=="DSG-SHARED","VM")
    raw=MODULE.read_bytes()
    require(sha256(raw).hexdigest()==CAPACITY_HASH,"CAPACITY_MODULE")
    sys.path.insert(0,str(MODULE.parent))
    scope=dict(__name__="capacity_only")
    exec(compile(raw,str(MODULE),"exec"),scope)
    rows=[]
    for name in ("riscontro.json","riscontro-maschere.json"):
        result=json.loads((root/name).read_bytes())
        rows.extend(result["files"])
    paths=set()
    for row in rows:
        path=Path(row["path"])
        info=path.stat(follow_symlinks=False)
        require(path.drive=="O:" and path.resolve(strict=True)==path and path not in paths and
                stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
                info.st_file_attributes & stat.FILE_ATTRIBUTE_COMPRESSED and
                info.st_size==row["logicalBytes"] and not
                info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "FITS_IDENTITY")
        with path.open("rb") as stream:
            require(file_digest(stream,"sha256").hexdigest()==row["sha256"],"FITS_HASH")
        paths.add(path)
    require(len(paths)==21,"FITS_COUNT")
    available=scope["available_memory"]()
    available["outputBytes"]=shutil.disk_usage("O:\\").free
    available["registryVolumeBytes"]=shutil.disk_usage("K:\\").free
    minimum=dict(physicalBytes=scope["MIN_PHYSICAL"],commitBytes=scope["MIN_COMMIT"],
                 outputBytes=scope["tracked_output_bytes"](scope["allocation_unit"]("O:\\")),
                 registryVolumeBytes=4*scope["allocation"](scope["RECORD_LIMIT"],scope["allocation_unit"]("K:\\")))
    result=dict(schema="BKL046_MARS_V9_ZTF_CAPACITY_READBACK_V1",host="DSG-SHARED",
                utc=datetime.now(timezone.utc).isoformat(),verifiedFiles=len(paths),
                available=available,minimum=minimum,headroom={k:available[k]-v for k,v in minimum.items()},
                capacityPass=all(available[k]>=v for k,v in minimum.items()),
                allocatedReclaimed=sum(r["allocatedBefore"]-r["allocatedAfter"] for r in rows),
                trackedArtifactsOnly=True,nativePeakMeasured=False,canonicalRecordsRead=False,
                nativeAdmissionRequested=False,PixInsightStarted=False)
    with output.open("x", encoding="utf-8") as writer:
        writer.write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))