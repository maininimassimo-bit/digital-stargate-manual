from hashlib import file_digest
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from astropy.io import fits


HERE = Path(__file__).parent
PLAN = json.loads((HERE / "protocollo.json").read_bytes())
PATTERN = re.compile(r"DECamMasterCal_\d+")
records = {}
with (HERE.parent / PLAN["archive"]).open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != PLAN["archiveSha256"]:
        raise ValueError("Archived headers differ")
    stream.seek(0)
    with ZipFile(stream) as archive:
        for label in PLAN["flatKeys"]:
            with fits.open(BytesIO(archive.read(label+"-S12.fits")), disable_image_compression=True) as images:
                history = "".join(str(row) for frame in images for row in frame.header.get("HISTORY", []))
                records[label] = {"pipelineVersion": images[0].header["PLVER"],
                                  "namedUpstreamCalibrationSets": sorted(set(PATTERN.findall(history))),
                                  "rawCombinationMembershipVerified": False}
result = {"headers": records, "sourceArchiveSha256": PLAN["archiveSha256"],
          "sharedUpstream2023": bool(set.intersection(*(set(row["namedUpstreamCalibrationSets"])
                                    for name, row in records.items() if name != "m83"))),
          "nativeStarted": False}
with (HERE / "provenienza.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result, out, sort_keys=True, indent=2)
    out.write("\n")
