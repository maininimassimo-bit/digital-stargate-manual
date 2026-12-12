"""Summarize Linux resource samples only after the existing result verifier seals the run."""
from hashlib import sha256
import json
from pathlib import Path
import sys

KIB=1024
SWAP_LIMIT=48*1024**3
SCRATCH_LIMIT=40*1024**3


def parse_samples(raw):
    lines=raw.decode("ascii").splitlines()
    result=[]
    tail_incomplete=False
    for i,line in enumerate(lines):
        fields=line.split()
        if len(fields)!=5:
            if i==len(lines)-1 and len(fields) in (1,4) and all(f.isdecimal() for f in fields):
                tail_incomplete=True
                continue
            raise ValueError(f"Malformed sample at line {i+1}")
        clock,rss,swap_free,used,free=map(int,fields)
        if min(clock,rss,swap_free,used,free)<0 or not 0<rss or swap_free*KIB>SWAP_LIMIT or used+free>SCRATCH_LIMIT:
            raise ValueError(f"Sample outside configured device sizes: line {i+1}")
        if result and clock<=result[-1][0]:
            raise ValueError("Non-increasing guest sample clock")
        result.append((clock,rss,swap_free,used,free))
    if not result:
        raise ValueError("No complete sample")
    return result,tail_incomplete


def summarize(archive):
    proof_raw=(archive/"riscontro-scipost.json").read_bytes()
    proof=json.loads(proof_raw)
    if not proof["archiveContentVerified"] or proof["verifiedInputIfus"]!=24:
        raise ValueError("Archive was not verified for all IFUs")
    samples_raw=(archive/"resource-samples.txt").read_bytes()
    samples,incomplete=parse_samples(samples_raw)
    if (archive/"exit-code.txt").read_text().strip()!="0":
        raise ValueError("The archived recipe did not return zero")
    sample_range=samples[-1][0]-samples[0][0]
    return dict(schema="BKL046_A826_VERIFIED_GUEST_RESOURCES_V1",stage=proof["stage"],
                archiveReceiptSha256=sha256(proof_raw).hexdigest(),tarSha256=proof["tarSha256"],
                resourceSamplesSha256=sha256(samples_raw).hexdigest(),completeSamples=len(samples),
                incompleteTerminalSampleIgnored=incomplete,
                firstSampleUnixUtc=samples[0][0],lastSampleUnixUtc=samples[-1][0],
                sampledWallSeconds=sample_range,maximumSampledVmHwmBytes=max(r[1] for r in samples)*KIB,
                minimumSampledSwapFreeBytes=min(r[2] for r in samples)*KIB,
                maximumSampledScratchUsedBytes=max(r[3] for r in samples),
                minimumSampledScratchFreeBytes=min(r[4] for r in samples),
                guestSwapPageIns=proof["counterDelta"]["pswpin"],
                guestSwapPageOuts=proof["counterDelta"]["pswpout"],
                guestOomKills=proof["counterDelta"]["oom_kill"],
                peakSampledNotIndependentRssMeasurement=True,scientificClosure=False)


def main(archive,output):
    result=summarize(archive)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
