"""Acquire and verify the full historical A826 master bias and master flat."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from urllib.request import Request,urlopen

root, out = map(Path,sys.argv[1:3])
mode = sys.argv[3]
if mode not in ("fetch","verify"):
    raise ValueError("Choose fetch or verify")
prior=root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
pin="b049e64409a36bcbed5cdf27ad536b4b9d192d96066aa06354eaa02abc820499"
ledger=(prior/"riscontro-calibrazioni.json").read_bytes()
if sha256(ledger).hexdigest()!=pin:
    raise ValueError("Prior calibration inventory differs")
targets=[r for r in json.loads(ledger)["candidateFiles"] if not r["fullArtifact"]]
if {r["category"] for r in targets}!={"MASTER_BIAS","MASTER_FLAT"} or len(targets)!=2:
    raise ValueError("Unexpected master set")

def obtain(item):
    prefix=(prior/item["archivedFile"]).read_bytes()
    if sha256(prefix).hexdigest()!=item["sha256"] or not item["exactRequestedName"]:
        raise ValueError("Unpinned archive lead")
    expected=item["availableArchiveBytes"]
    dest=out/(Path(item["archivedFile"]).stem+".fits")
    if mode=="fetch" and not dest.exists():
        stage=dest.with_suffix(".part")
        request=Request(item["url"],headers={"Accept-Encoding":"identity"})
        with urlopen(request,timeout=60) as response:
            if response.status!=200 or int(response.headers.get("Content-Length",0))!=expected:
                raise ValueError(f"Incorrect archive length: {item['category']} ({response.status})")
            with stage.open("xb") as local:
                original=response.read(len(prefix))
                if original!=prefix:
                    raise ValueError("Archive changed since prefix verification")
                local.write(original)
                total=len(original)
                before=total
                while total<expected:
                    block=response.read(min(4*1024*1024,expected-total))
                    if not block:
                        raise ValueError(f"Truncated {item['category']} at {total}")
                    local.write(block)
                    total+=len(block)
                    if total-before>=512*1024*1024:
                        print(f"{item['category']} {total}/{expected}",flush=True)
                        before=total
                if response.read(1):
                    raise ValueError("Server returned more bytes than announced")
        stage.rename(dest)
    if dest.stat().st_size!=expected:
        raise ValueError("Stored size differs")
    with dest.open("rb") as file:
        if file.read(len(prefix))!=prefix:
            raise ValueError("Stored prefix differs")
        file.seek(0)
        digest=file_digest(file,"sha256").hexdigest()
    return dict(category=item["category"], originalName=item["originalName"], archiveID=item["archiveID"],
                file=dest.name,size=expected,sha256=digest,prefixSha256=item["sha256"],url=item["url"])

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(obtain,targets))
path=out/("riscontro.json" if mode=="fetch" else "replica.json")
report=dict(schema="BKL046_A826_COMPLETE_MASTER_CALIBRATIONS_V1",priorCalibrationManifestSha256=pin,
            fullMasterFiles=records, historicalPixelTablesRecovered=False)
with path.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
