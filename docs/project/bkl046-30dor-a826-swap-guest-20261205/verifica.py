"""Verify the ran guest, all filled page markers and the dedicated swap result."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

log,seed,swap,output=map(Path,sys.argv[1:])
lines=log.read_text(encoding="utf-8").splitlines()
markers=[line.removeprefix("DSG_SWAP_RESULT ") for line in lines if line.startswith("DSG_SWAP_RESULT ")]
if lines.count("DSG_SWAP_OK")!=1 or len(markers)!=1 or any(line.startswith("DSG_SWAP_ABORT") for line in lines):
    raise ValueError("Guest did not confirm the entire swap trial")
case=json.loads(markers[0])
delta=case["counterDelta"]
if not (case["allPagesVerified"] and delta["pswpin"]>0 and delta["pswpout"]>0 and delta["oom_kill"]==0
        and case["bytesTouched"]==1152*1024*1024 and case["pageSize"]==4096
        and case["bytesTouched"]>case["usableRamKiB"]*1024
        and case["afterFill"]["usedKiB"]>0 and case["afterRead"]["usedKiB"]>0):
    raise ValueError("Guest result omits the expected paging counters")
digest=sha256()
for pos in range(0,case["bytesTouched"],case["pageSize"]):
    digest.update(struct.pack("<QQ",pos,pos ^ 0xA82651C0FFEE2026))
if case["sampleSha256"]!=digest.hexdigest():
    raise ValueError("Page sequence digest mismatch")
if swap.stat().st_size!=3*1024**3:
    raise ValueError("The swap image is not the expected constrained trial disk")
with swap.open("rb") as file:
    if file.read(4096)[-10:]!=b"SWAPSPACE2":
        raise ValueError("Expected guest swap signature on the archived block image")
report=dict(seedSha256=sha256(seed.read_bytes()).hexdigest(),
            swapImageBytes=swap.stat().st_size,swapSignature="SWAPSPACE2",
            pagingTrial=case,guestSwapDisabledAtExit=True,
            fullSkyRecipeExecuted=False,windowsPagingSettingsChanged=False)
with output.open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(report,sort_keys=True))
