from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
import re
from pathlib import Path
import sys
import urllib.request
from urllib.parse import quote

from astropy.io import fits
from unlzw3 import unlzw

base = Path(sys.argv[1])
ids = (
    "ONTT.1993-01-03T02:31:18.000", "ONTT.1993-01-04T02:36:54.000",
    "ONTT.1993-01-04T02:39:15.000", "ONTT.1996-01-24T06:16:57.000",
    "ONTT.1993-01-04T06:13:03.000", "ONTT.1993-01-04T06:34:50.000",
    "ONTT.1993-01-04T07:00:46.000", "ONTT.1993-01-04T07:29:01.000",
    "ONTT.1993-01-04T07:33:10.000", "ONTT.1993-01-04T08:02:10.000",
    "ONTT.1993-01-04T08:27:23.000",
)

def one(archive_id):
    leaf = archive_id.replace(":", "-")
    url = "https://dataportal.eso.org/dataPortal/file/" + quote(archive_id, safe=".:")
    path = base / "emmi-direct-fits" / (leaf+".fits.Z")
    with urllib.request.urlopen(url,timeout=22) as response:
        wire = response.read(12*1024*1024+1)
        declared = response.headers.get("Content-Length")
        if response.status != 200 or not wire.startswith(b"\x1f\x9d") or len(wire) > 12*1024*1024:
            raise ValueError(f"{archive_id}: unexpected ESO response")
        if declared is not None and len(wire) != int(declared):
            raise ValueError(f"{archive_id}: incomplete HTTP entity")
    fresh_raw = unlzw(wire)
    preserved = path.read_bytes() if path.exists() else wire
    raw = unlzw(preserved)
    def normalize_receipt(payload):
        with fits.open(BytesIO(payload), memmap=False) as hdus:
            header_end = hdus[0].fileinfo()["datLoc"]
        header = payload[:header_end]
        data = payload[header_end:]
        pattern = rb"(?<=COMMENT processed by hotfly version 2\.1 on )\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}(?= UT)"
        return re.sub(pattern, b"0000-00-00T00:00:00.000", header) + data

    if normalize_receipt(raw) != normalize_receipt(fresh_raw):
        raise ValueError(f"{archive_id}: ESO reread differs beyond its processing timestamp")
    if not path.exists():
        with path.open("xb") as out:
            out.write(preserved)
    with fits.open(BytesIO(raw), memmap=False, checksum=True) as hdus:
        hdus.verify("exception")
        if len(hdus) != 1 or hdus[0].data.ndim != 2:
            raise ValueError(f"{archive_id}: unexpected FITS structure")
        hd = hdus[0]
        if hd.header["ARCFILE"].strip().removesuffix(".Z").removesuffix(".fits") != archive_id:
            raise ValueError(f"{archive_id}: FITS archive identity differs")
        info=hd.fileinfo()
        if info["datLoc"]+info["datSpan"] != len(raw):
            raise ValueError(f"{archive_id}: uncompressed size differs from FITS layout")
        if "CHECKSUM" in hd.header and hd.verify_checksum() != 1:
            raise ValueError(f"{archive_id}: invalid FITS checksum")
        if "DATASUM" in hd.header and hd.verify_datasum() != 1:
            raise ValueError(f"{archive_id}: invalid FITS data checksum")
        data = hd.data
        return dict(archiveId=archive_id,url=url,wireBytes=len(preserved),
                    wireSha256=sha256(preserved).hexdigest(), freshWireSha256=sha256(wire).hexdigest(),
                    onlyHotflyTimeMayVary=True, pixelBlockSha256=sha256(raw[info["datLoc"]:]).hexdigest(),
                    fitsBytes=len(raw), fitsSha256=sha256(raw).hexdigest(),
                    object=hd.header["OBJECT"], imageAxes=[int(hd.header["NAXIS1"]),int(hd.header["NAXIS2"])],
                    fitsChecksumPresent="CHECKSUM" in hd.header, finiteImagePixels=int((data == data).sum()))

def try_one(archive_id):
    try:
        return one(archive_id)
    except (OSError, ValueError) as exc:
        return dict(archiveId=archive_id, errorType=type(exc).__name__, error=str(exc))

with ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(try_one, ids))
report=dict(schema="BKL046_NGC1850_EMMI_ARCHIVE_CUSTODY_V1", unlzwVersion="0.2.3",
            unlzwWheelSha256=sys.argv[2], frames=results, wcsQualified=False,
            source617SlitAssignmentKnown=False, spectrumExtracted=False,
            datalinkExampleBytes=908293, datalinkExampleActualBytes=results[2].get("wireBytes"))
out=base / "EMMI-originali-scaricati.json"
with out.open("x", encoding="utf-8", newline="\n") as handle:
    json.dump(report,handle,indent=2)
    handle.write("\n")
print(json.dumps([(row["archiveId"],row.get("imageAxes",row.get("error"))) for row in results]))
