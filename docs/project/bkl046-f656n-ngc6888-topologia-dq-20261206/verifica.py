"""Describe topology of archived NGC 6888 WFC3 F656N DQ4096 footprints."""
from contextlib import ExitStack
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys

sys.path.insert(0,sys.argv[2])
from astropy.io import fits
import numpy as np
from scipy.ndimage import label

BASE=Path(__file__).parent.parent
REPLAY=BASE/"BKL046-F656N-NGC6888-replay-DrizzlePac-20261205"
STAGES=BASE/"BKL046-F656N-NGC6888-stadi-DQ-20261205"
PINS={
    "archivedInputs":"40b17463ee792077fb1c140556a0ac4520f8e1b81a974b6f21cc779c51f87d22",
    "stageComparison":"40e714e80d976d1c5ce29011657ddeef60c1834c6c37e1a673ddf4d9263302a3",
    "inventoryCode":"9024286d3d66dae06e6d46d38ee817f2d351648ab9f3ba73a8e39ffeb617d6f9",
}
GEOMETRY=("CCDCHIP","LTV1","LTV2","LTM1_1","LTM1_2","LTM2_1","LTM2_2","BINAXIS1","BINAXIS2")
BIT=4096


def verify(path,key):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=PINS[key]:
            raise ValueError(f"{path.name}: fingerprint differs")


def describe(mask):
    support=int(mask.sum())
    counts={}
    for key,structure in (("4",None),("8",np.ones((3,3),dtype=bool))):
        matrix,n=label(mask,structure=structure)
        sizes=np.bincount(matrix.ravel(),minlength=n+1)[1:]
        del matrix
        if sizes.sum()!=support or len(sizes)!=n:
            raise ValueError("Component inventory does not reconcile the mask")
        largest=np.sort(sizes)[-5:][::-1].tolist()
        counts[key]=dict(components=int(n), onePixel=int(np.count_nonzero(sizes==1)),
                         clustersAtLeast100Pixels=int(np.count_nonzero(sizes>=100)),
                         pixelsInClustersAtLeast100=int(sizes[sizes>=100].sum()),
                         largestSizes=largest)
    y_chunks=np.array_split(mask,4,axis=0)
    tiles=[[int(tile.sum()) for tile in np.array_split(rows,8,axis=1)] for rows in y_chunks]
    assert sum(map(sum,tiles))==support
    adjacent={
        "horizontal":int(np.count_nonzero(mask[:,:-1]&mask[:,1:])),
        "vertical":int(np.count_nonzero(mask[:-1,:]&mask[1:,:])),
    }
    return dict(pixels=support,connected=counts,tileCountsY4X8=tiles,adjacentPairs=adjacent)


def execute():
    inv=REPLAY/"verifica-ingressi.py"
    verify(inv,"inventoryCode")
    code=runpy.run_path(str(inv))
    visits,flt,flc=code["inventory"](REPLAY)
    manifest=REPLAY/"ingressi-replay-a.json"
    verify(manifest,"archivedInputs")
    archived=json.loads(manifest.read_bytes())["archiveInputs"]
    original=STAGES/"riscontro-a.json"
    verify(original,"stageComparison")
    previous=json.loads(original.read_bytes())["exposures"]
    rows={}
    for visit,record in sorted(visits.items()):
        for exposure in sorted(record["members"]):
            files={name:paths[exposure] for name,paths in (("flt",flt),("flc",flc))}
            expected=archived[visit][exposure]
            with ExitStack() as context:
                hdus={}
                for name,(path,digest,size) in files.items():
                    assert expected[name]["bytes"]==size and expected[name]["sha256"]==digest
                    code["verify"](path,digest,size)
                    file=context.enter_context(fits.open(path,memmap=True))
                    assert file[0].header["ROOTNAME"].lower()==exposure and file[0].header["ASN_ID"].lower()==visit
                    hdus[name]=file
                chips={}
                for index,chip in ((1,"2"),(2,"1")):
                    for stage,file in hdus.items():
                        sci=file["SCI",index]
                        header=sci.header
                        assert str(header["CCDCHIP"])==chip
                        assert sha256(header.tostring().encode("ascii")).hexdigest()==expected[stage]["chips"][chip]["scienceHeaderSha256"]
                    a,b=(hdus[name]["DQ",index] for name in ("flt","flc"))
                    assert a.shape==b.shape==(2051,4096)
                    assert all(a.header.get(k)==b.header.get(k) for k in GEOMETRY)
                    left,right=(np.bitwise_and(hdu.data,BIT)!=0 for hdu in (a,b))
                    metrics={
                        "both":describe(left&right),
                        "fltOnly":describe(left&~right),
                        "flcOnly":describe(right&~left),
                        "fltAll":describe(left),
                        "flcAll":describe(right),
                    }
                    if exposure in previous:
                        baseline=previous[exposure]["byChip"][chip]
                        assert [metrics[k]["pixels"] for k in ("both","fltOnly","flcOnly")]==[
                            baseline[k] for k in ("bitBoth","bitFltOnly","bitFlcOnly")]
                    assert metrics["both"]["pixels"]+metrics["fltOnly"]["pixels"]==metrics["fltAll"]["pixels"]
                    assert metrics["both"]["pixels"]+metrics["flcOnly"]["pixels"]==metrics["flcAll"]["pixels"]
                    chips[chip]=metrics
                rows[exposure]=dict(visit=visit,byChip=chips)
    assert len(rows)==5
    return dict(schema="BKL046_NGC6888_DQ4096_SPATIAL_TOPOLOGY_V1",pins=PINS,
                inputFilesVerified=10,exposures=len(rows),chipPairs=10,pairedDetectorPositions=10*2051*4096,
                previouslyCountedChipPairsReproduced=4,flagsDescribeArchiveNotPerPixelTruth=True,
                rawFlagChangesMade=False,astroDrizzleReplayCompleted=False,scientificClosure=False,rows=rows)


if __name__=="__main__":
    report=execute()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")
