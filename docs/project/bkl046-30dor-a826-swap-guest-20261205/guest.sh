#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SWAP_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
device=/dev/disk/by-id/virtio-DSGA826SWAP
test "$(lsblk -dn -o TYPE "$device")" = disk
test "$(blockdev --getsize64 "$device")" -eq 3221225472
test "$(blockdev --getro "$device")" -eq 0
test -z "$(blkid -p "$device" || true)"
test "$(tail -n +2 /proc/swaps | wc -l)" -eq 0
mkswap -L DSG-A826-PROBE "$device"
swapon -p 10 "$device"
test "$(tail -n +2 /proc/swaps | wc -l)" -eq 1
export DSG_SWAP_DEVICE="$(readlink -f "$device")"
echo DSG_SWAP_BEGIN
python3 - <<'PY'
import hashlib, json, mmap, os, struct, time
from pathlib import Path

page_size=mmap.PAGESIZE
size=1152*1024*1024

def counters():
    vals=dict(line.split() for line in Path("/proc/vmstat").read_text().splitlines())
    return {key:int(vals[key]) for key in ("pswpin","pswpout","oom_kill")}

def swap():
    rows=Path("/proc/swaps").read_text().splitlines()[1:]
    if len(rows)!=1:
        raise ValueError(f"Unexpected active swap entries: {rows}")
    path,kind,size,used,priority=rows[0].split()
    if path!=os.environ["DSG_SWAP_DEVICE"] or kind!="partition":
        raise ValueError("Swap is not the selected guest block device")
    return {"device":path,"sizeKiB":int(size),"usedKiB":int(used),"priority":int(priority)}

mem_total=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:")))
assert size>mem_total*1024
start=time.monotonic()
before=counters()
digest=hashlib.sha256()
with mmap.mmap(-1,size) as region:
    for position in range(0,size,page_size):
        struct.pack_into("<QQ",region,position,position,position ^ 0xA82651C0FFEE2026)
    after_fill=swap()
    if not after_fill["usedKiB"]>0:
        raise ValueError("No pages stored on swap")
    for position in range(0,size,page_size):
        a,b=struct.unpack_from("<QQ",region,position)
        if a!=position or b!=position ^ 0xA82651C0FFEE2026:
            raise ValueError("Reloaded page differs")
        digest.update(struct.pack("<QQ",a,b))
    after_read=swap()
    after=counters()
delta={key:after[key]-before[key] for key in before}
if not (delta["pswpin"]>0 and delta["pswpout"]>0 and delta["oom_kill"]==0):
    raise ValueError(f"Unexpected paging counters: {delta}")
report=dict(allPagesVerified=True,bytesTouched=size,pageSize=page_size,usableRamKiB=mem_total,
            sampleSha256=digest.hexdigest(),afterFill=after_fill,afterRead=after_read,
            counterDelta=delta,elapsedSeconds=round(time.monotonic()-start,3))
print("DSG_SWAP_RESULT "+json.dumps(report,sort_keys=True),flush=True)
PY
swapoff "$device"
test "$(tail -n +2 /proc/swaps | wc -l)" -eq 0
echo DSG_SWAP_OK