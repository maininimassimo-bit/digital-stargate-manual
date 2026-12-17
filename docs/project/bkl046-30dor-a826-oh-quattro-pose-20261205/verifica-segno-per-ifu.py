"""Check which A826 fourth-pose contrasts persist across detector units."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROLLUP="2fe33819177677fa98df9e66f6a35ac771bea1279b78757b1b2a04c40054acf7"
AXES=("pose4MinusSky","pose4MinusPose1","pose4MinusPose2","pose4MinusPose3")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rollup",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    raw=args.rollup.read_bytes()
    if sha256(raw).hexdigest()!=ROLLUP:
        raise ValueError("Frozen A826 rollup differs")
    aggregate=json.loads(raw)
    ids=[str(x) for x in range(1,25)]
    if not aggregate["completeIfuCoverage"] or aggregate["ifus"]!=list(range(1,25)):
        raise ValueError("Incomplete detector coverage")
    by_offset=aggregate["byOffsetAngstrom"]
    output={}
    for axis in AXES:
        obs={offset:by_offset[offset][axis] for offset in ("0","-8","8")}
        if any(set(value["byIfu"])!=set(ids) for value in obs.values()):
            raise ValueError("Detector groups differ across bands")
        per_ifu={}
        for ifu in ids:
            center,blue,red=(obs[offset]["byIfu"][ifu]["median"] for offset in ("0","-8","8"))
            background=max(abs(blue),abs(red))
            per_ifu[ifu]={"central":center,"blueControl":blue,"redControl":red,
                          "positiveAboveBothControls":center>background,
                          "negativeLargerThanBothControls":center<-background}
        output[axis]={
            "centralPositiveCount":sum(row["central"]>0 for row in per_ifu.values()),
            "centralNegativeCount":sum(row["central"]<0 for row in per_ifu.values()),
            "centralAboveBothControlMagnitudes":sum(row["positiveAboveBothControls"] for row in per_ifu.values()),
            "centralNegativeBeyondBothControlMagnitudes":sum(row["negativeLargerThanBothControls"] for row in per_ifu.values()),
            "allLeaveOneIfuMediansPositive":all(value>0 for value in obs["0"]["leaveOneIfuOutMedian"].values()),
            "byIfu":per_ifu,
        }
    negative_common=[int(ifu) for ifu in ids if all(output[axis]["byIfu"][ifu]["central"]<0 for axis in AXES[1:])]
    report={"schema":"BKL046_A826_OH_FOURTH_POSE_IFU_SIGN_V1","rollupSha256":ROLLUP,
            "contrastResults":output,"negativeInAllPriorPoseComparisons":negative_common,
            "physicalSkyModelVerified":False,"registeredCelestialAperture":False}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    main()
