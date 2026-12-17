import hashlib
import json
import re
import sys
from pathlib import Path

here = Path(__file__).parent
root = here.parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits


def verified(path, pin):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != pin:
        raise ValueError(f"Pin difforme: {path.name}")
    return content


raw = root / "BKL046-DECam-dome-flat-holdout-catalogo-v521"
master = root / "BKL046-DECam-S12-provenienza-InstCal-v527"
raw_receipt = json.loads(verified(raw / "selezione.json",
    "96e37e2fd48a9e654ba01fb8a68761c57bc9a9ce6c6715655fddc5c1491d27c1"))
master_receipt = json.loads(verified(master / "acquisizione-master.json",
    "b3f7dcbc0264f4fa2799399519c68e79fc6cbd1a6b4ecaa0fd049f77c61af795"))
master_windows = {"CAL21B_20210905":"2020B-0253", "DEC21A_20210305":"2021A-0244",
                  "DEC21A_DB20210415":"2021A-0923"}
seen_archive = set()
results = []
for m in master_receipt["records"]:
    filename = m["flatfil"]
    prefix = filename.removesuffix("_23.fits")
    signature, window = next((stem, value) for stem, value in master_windows.items() if prefix.startswith(stem+"_"))
    with (master / m["file"]).open("rb") as file:
        if hashlib.file_digest(file,"sha256").hexdigest() != m["sha256"] or not m["allChecksumsValid"]:
            raise ValueError("Estratto master difforme")
    with fits.open(master / m["file"],lazy_load_hdus=True) as image:
        h = image["S12"].header
        if h["CCDNUM"] != 23:
            raise ValueError("Identita S12 difforme")
        history = list(h.get("HISTORY",[]))
    markers = [(i, re.fullmatch(r"DESDM: (\d+) input files",line.strip())) for i,line in enumerate(history)]
    start, match = next((i, matched) for i,matched in markers if matched)
    declared = int(match[1])
    if sum(bool(matched) for _,matched in markers) != 1 or declared != 11:
        raise ValueError("Dichiarazioni HISTORY inattese")
    exposures = []
    for line in history[start+1:start+1+declared]:
        found = re.fullmatch(re.escape(prefix)+r"-(\d{6})(\d{6})_23\.fits",line.strip())
        if not found:
            raise ValueError("Formato nome ingresso difforme")
        exposures.append("c4d_"+found[1]+"_"+found[2])
    if len(set(exposures)) != declared:
        raise ValueError("Ingressi HISTORY mancanti o duplicati")
    scope = raw_receipt["windows"][window]
    catalogue = json.loads(verified(raw / f"{window}.reply.json", scope["replySha256"]))
    by_visit = {}
    for row in catalogue[1:]:
        item = re.fullmatch(r"(c4d_\d{6}_\d{6})_[a-z]+\.fits\.fz",Path(row["archive_filename"]).name)
        if item is None or item[1] in by_visit:
            raise ValueError("Identita archivio ambigua")
        by_visit[item[1]] = row["md5sum"]
    if set(by_visit) != set(exposures):
        raise ValueError("Insieme HISTORY diverso dal catalogo")
    matched = [by_visit[visit] for visit in exposures]
    if seen_archive.intersection(matched):
        raise ValueError("Ingressi condivisi tra i gruppi")
    seen_archive.update(matched)
    selected = [row["md5sum"] for row in scope["selected"]]
    if len(selected) != 2 or not set(selected).issubset(matched):
        raise ValueError("Campione v521 fuori dalla composizione")
    results.append({"flatfil":filename, "masterArchiveMd5":m["archiveMd5"],"scienceProgram":window,
                    "declared":declared, "inputIdentities":[{"visit":i,"archiveMd5":by_visit[i]} for i in exposures],
                    "selectedV521Inputs":selected})
print(json.dumps({"schema":"BKL046_DECAM_MASTER_DOME_MEMBERSHIP_V1","masters":results,
                  "uniqueArchiveInputs":len(seen_archive),"sameNightSampleIndependent":False,
                  "scientificClosure":False},indent=2,sort_keys=True))
