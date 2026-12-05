"""Check alternative ESO LSF distributions against the original sky-input identity."""
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from xml.etree import ElementTree as ET

root, work, runtime, output = map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

previous = root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
record = (previous/"riscontro-calibrazioni.json").read_bytes()
if sha256(record).hexdigest()!="b049e64409a36bcbed5cdf27ad536b4b9d192d96066aa06354eaa02abc820499":
    raise ValueError("Calibration inventory changed")
only_lsf, = [r for r in json.loads(record)["candidateFiles"] if r["category"]=="LSF_PROFILE"]
reference = (previous/only_lsf["archivedFile"]).read_bytes()
if sha256(reference).hexdigest()!=only_lsf["sha256"]:
    raise ValueError("Archive LSF changed")
expected = "MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits"
sky_xml = (work/"CalSelector-cielo.xml").read_bytes()
votable = ET.fromstring(sky_xml)
table, = votable.findall(".//{*}RESOURCE/{*}TABLE")
fields = [f.attrib["name"] for f in table.findall("{*}FIELD")]
rows = [dict(zip(fields,[(v.text or "").strip() for v in node],strict=True))
        for node in table.findall(".//{*}TABLEDATA/{*}TR")]
sky_lsf_rows = [r["access_url"] for r in rows if r["eso_category"]=="LSF_PROFILE"]
if sky_lsf_rows != [only_lsf["url"]]:
    raise ValueError("Sky archive association provides an unexamined LSF")

kits_dir=root/"BKL046-30Dor-A826-mappa-calibrazioni-20261204"
def compare(data, tag):
    with fits.open(BytesIO(data),memmap=False) as f, fits.open(BytesIO(reference),memmap=False) as ref:
        channels = [h.name for h in f if h.data is not None]
        if sorted(c.split(".")[0] for c in channels)!=[f"CHAN{i:02}" for i in range(1,25)]:
            raise ValueError(f"Unexpected LSF channel layout: {channels}")
        equal = []; shapes = {}; maximum = {}
        references={h.name.split(".")[0]:h for h in ref if h.data is not None}
        if len(references)!=24:
            raise ValueError(f"Unexpected archive LSF channels: {list(references)}")
        for chan in channels:
            lhs,rhs = f[chan].data,references[chan.split(".")[0]].data
            shapes[chan] = [list(lhs.shape),list(rhs.shape)]
            if lhs.shape==rhs.shape and lhs.dtype.names==rhs.dtype.names:
                fields=[(lhs[k],rhs[k]) for k in lhs.dtype.names] if lhs.dtype.names else [(lhs,rhs)]
                if all(np.array_equal(a,b,equal_nan=True) for a,b in fields):
                    equal.append(chan)
                differences=[]
                for a,b in fields:
                    valid=np.isfinite(a)&np.isfinite(b)
                    if valid.any():
                        differences.append(float(np.max(np.abs(a[valid].astype(float)-b[valid]))))
                if differences:
                    maximum[chan]=max(differences)
        return dict(version=tag,sha256=sha256(data).hexdigest(),originalName=f[0].header.get("ORIGFILE"),
                    date=f[0].header.get("DATE"),dateObs=f[0].header.get("DATE-OBS"),
                    extensionNames=channels,
                    exactOriginalName=f[0].header.get("ORIGFILE")==expected,
                    channelsEqualToScienceArchive=equal,shapeCompared=shapes,maximumAbsoluteDiff=maximum)

result=[]
for version in ("1.0","1.0.1","1.0.4","1.6","1.6.2"):
    path=(work if version.startswith("1.0") else kits_dir)/f"muse-kit-{version}.tar.gz"
    expected_kit_sha={
        "1.0":"bc7a573473ecff226a56dc24fd6e94c831edb90ba47ef12fa5e34e0d8fb7b620",
        "1.0.1":"879ebca57dca5c5745fc370c9fb0b43fcb3d1fc3ae76192515c09797add72adc",
        "1.0.4":"c1af8b4b90e8ed01989f5b51ffa89280d73c8112c82e8a1e312ffeeedeff063a",
        "1.6":"6c4715cd3e3a1a9986a319a256ccbbdb0d992931c8ada342c1de40635bed44d6",
        "1.6.2":"a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a",
    }[version]
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=expected_kit_sha:
            raise ValueError("Pinned ESO kit changed")
    with tarfile.open(path) as outer:
        inner,=[m for m in outer.getmembers() if m.name.endswith(f"/muse-calib-{version}.tar.gz")]
        with tarfile.open(fileobj=BytesIO(outer.extractfile(inner).read())) as archive:
            member,=[m for m in archive.getmembers() if Path(m.name).name=="lsf_profile_slow_wfm-e.fits"]
            candidate=archive.extractfile(member).read()
    row=compare(candidate,version)
    row["archiveMember"]=member.name
    dest=work/f"LSF-WFM-E-kit-{version}.fits"
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(candidate)
    elif dest.read_bytes()!=candidate:
        raise ValueError("Archived kit calibration differs")
    result.append(row)

report=dict(schema="BKL046_A826_SKY_LSF_ALTERNATIVE_SOURCE_V2",
            expectedHistoricalOriginalName=expected,
            skyCalSelectorSha256=sha256(sky_xml).hexdigest(),
            skyCalSelectorLsfOriginal=only_lsf["originalName"],
            skyCalSelectorLsfArchive=only_lsf["archiveID"],
            kitComparisons=result,
            exactSkyLsfLocated=any(r["exactOriginalName"] for r in result))
with output.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
