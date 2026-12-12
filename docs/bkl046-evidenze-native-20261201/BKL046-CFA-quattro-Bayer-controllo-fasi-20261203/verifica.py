from collections import Counter
from fractions import Fraction as Q
import json
from pathlib import Path
import math
import sys


PATTERNS=("RGGB","BGGR","GRBG","GBRG")
PHASES={
    "repeated": ((Q(0), Q(0)),)*4,
    "halfPixelGrid": ((Q(0),Q(0)),(Q(1,2),Q(0)),(Q(0),Q(1,2)),(Q(1,2),Q(1,2))),
    "oneAxisNativePixel": ((Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(0)),(Q(1),Q(0))),
    "fullCfaPhaseGrid": ((Q(0),Q(0)),(Q(1),Q(0)),(Q(0),Q(1)),(Q(1),Q(1))),
}
DROP=(Q(1),Q(7,10))
OUTPUT=tuple((Q(2*x+1,4),Q(2*y+1,4)) for y in range(16) for x in range(16))
SIGNALS={
    "compact": (Q(15,4),Q(17,4),Q(13,4),Q(19,4)),
    "extended": (Q(2),Q(6),Q(3,2),Q(13,2)),
}
WEIGHTS=(Q(1),Q(3,2),Q(3,4),Q(5,4))


def overlap(low,high,left,right):
    return max(Q(0),min(high,right)-max(low,left))


def box_average(x,y,width,region):
    left,right,bottom,top=region
    half=width/2
    return (overlap(x-half,x+half,left,right)*overlap(y-half,y+half,bottom,top))/width**2


def native_axis(point,phase,width):
    nearest=math.floor(point-phase)
    half=width/2
    return [(k,length) for k in range(nearest-1,nearest+3)
            if (length:=overlap(point-Q(1,4),point+Q(1,4),k+phase-half,k+phase+half))]


def candidate(phase_set,drop):
    geometry=[]
    for x,y in OUTPUT:
        row=[]
        for frame,(dx,dy) in enumerate(phase_set):
            full=Q(0)
            for i,wx in native_axis(x,dx,drop):
                for j,wy in native_axis(y,dy,drop):
                    area=wx*wy
                    full+=area
                    row.append((frame,i,j,area))
            if drop==1 and full!=Q(1,4):
                raise ValueError("A full-size drop fails exact area partition")
        geometry.append(row)
    return geometry


def measure(pattern,channel,offsets,geometry,missing,different_weights):
    sums={name:Q(0) for name in SIGNALS}
    full={name:sum(box_average(x,y,Q(1,2),region)*Q(1,4) for x,y in OUTPUT) for name,region in SIGNALS.items()}
    supported_truth={name:Q(0) for name in SIGNALS}
    frame_count=Counter()
    for (x,y),cells in zip(OUTPUT,geometry,strict=True):
        used=[]
        for frame,i,j,area in cells:
            if pattern[(j%2)*2+i%2]!=channel or (missing and frame==3):
                continue
            weight=WEIGHTS[frame] if different_weights else Q(1)
            used.append((frame,i,j,area*weight))
        if not used:
            continue
        normal=sum(item[3] for item in used)
        frame_count[len({item[0] for item in used})]+=1
        # The exact normalized overlap weights must preserve any constant signal.
        if sum(13*item[3]/normal for item in used)!=13:
            raise ValueError("Normalized Square weights changed a constant")
        for name,region in SIGNALS.items():
            supported_truth[name]+=box_average(x,y,Q(1,2),region)*Q(1,4)
            for frame,i,j,weight in used:
                dx,dy=offsets[frame]
                sums[name]+=weight/normal*box_average(i+dx,j+dy,Q(1),region)*Q(1,4)
    if any(full[name]!=(region[1]-region[0])*(region[3]-region[2]) for name,region in SIGNALS.items()):
        raise ValueError("Output reference does not integrate the known support")
    return dict(covered=sum(frame_count.values()),distinctExposureCounts=dict(sorted(frame_count.items())),
                knownApertureAreaPixels=len(OUTPUT),flux={
                    name:dict(truth=float(full[name]),referenceOnCoveredFraction=float(supported_truth[name]/full[name]),
                              reconstructedOnCoveredFraction=float(sums[name]/full[name]),
                              exactReconstructedOnCoveredRatio=str(sums[name]/full[name]))
                    for name in SIGNALS})


def main():
    directory=Path(sys.argv[1])
    rows=[]
    for phase,offsets in PHASES.items():
        for drop in DROP:
            geometry=candidate(offsets,drop)
            for missing,weighted in ((False,False),(False,True),(True,False)):
                for pattern in PATTERNS:
                    for channel in "RGB":
                        observed=measure(pattern,channel,offsets,geometry,missing,weighted)
                        rows.append(dict(phaseSet=phase,pixfrac=str(drop),pattern=pattern,channel=channel,
                                         missingFourthExposure=missing,unequalWeights=weighted,**observed))
    def select(phase,pattern,color,minimum=Q(1)):
        chosen=[r for r in rows if r["phaseSet"]==phase and r["pattern"]==pattern and r["channel"]==color
                and r["pixfrac"]==str(minimum) and not r["missingFourthExposure"] and not r["unequalWeights"]]
        result,=chosen
        return result
    for pattern in PATTERNS:
        for color in "RGB":
            repeated=select("repeated",pattern,color)
            phase=select("fullCfaPhaseGrid",pattern,color)
            expected=128 if color=="G" else 64
            if repeated["covered"]!=expected or phase["covered"]!=256:
                raise ValueError("Known CFA phase coverage fails")
    report=dict(schema="BKL046_FOUR_BAYER_CFA_PHASE_COVERAGE_SQUARE_V1",
                patterns=PATTERNS,outputGrid=[16,16],outputPixelNativeWidth=.5,
                syntheticPhaseOffsets={k:[[str(a),str(b)] for a,b in v] for k,v in PHASES.items()},
                normalizedConstantConservedExactly=True,conditions=len(rows),rows=rows,
                kernel="Square",variable15Compared=False,nativeExecutions=0,scientificClosures=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()

