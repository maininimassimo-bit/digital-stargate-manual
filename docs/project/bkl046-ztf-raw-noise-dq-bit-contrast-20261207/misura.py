"""Separate extracted-source bit selection from remaining ZTF DQ flags."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/"BKL046-ZTF-Raw-Rumore-DQ-20261207"
PINS={
    "misura.py":"a478cbda5e4f9af7ccb6062edd2633908f9af9b1469fb16c4ed3c44f78f66e1a",
    "inputs.json":"c3ad5589ae6fac3424f43cbcf05f88c02e8954ce0130ada89f5cf0b6451f54d4",
    "riscontro-v2.json":"8e6a30ea0847dce25db21f122c13504d9474c86b03c4984de4a9a5c7bc5a937a",
}
SOURCE_BITS=(1<<1)|(1<<11)
MODES=("all","rejectSourceBits","rejectOtherBits","dqZero")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    need(digest(value)==sha,f"Pinned input changed: {path.name}")
    return value


def masks(first,second,np):
    bit_union=np.bitwise_or(first.astype(np.uint32),second.astype(np.uint32))
    all_good=np.ones(bit_union.shape,dtype=bool)
    no_source=(bit_union & SOURCE_BITS)==0
    no_other=(bit_union & np.uint32(~SOURCE_BITS & 0xFFFFFFFF))==0
    return (all_good,no_source,no_other,no_source&no_other)


def test_masks(np):
    a=np.array([[0,2,8,2048,1026]],dtype=np.uint16)
    b=np.array([[0,4,0,0,0]],dtype=np.uint16)
    result=masks(a,b,np)
    expected=([1,1,1,1,1],[1,0,1,0,0],[1,0,0,1,0],[1,0,0,0,0])
    need(all(np.array_equal(item[0],reference) for item,reference in zip(result,expected,strict=True)),
         "DQ selection fixture differs")


def assess(first,second,api,noise,native_parent,np):
    rows=dict(horizontal=[],vertical=[])
    cached=[]
    for cut_a,cut_b,residual in api["aligned_cells"](first,second,np):
        if residual>2:
            continue
        selected=masks(first["dq"][cut_a],second["dq"][cut_b],np)
        need(np.array_equal(selected[-1],first["good"][cut_a]&second["good"][cut_b]),"DQ-zero mask differs")
        if selected[-1].mean()<.5:
            continue
        cached.append([float(np.mean(condition)) for condition in selected])
        for direction in rows:
            group=[api["trial"](first,second,cut_a,cut_b,condition,direction,noise["MAD_SCALE"],np)
                   for condition in selected]
            if all(item is not None for item in group):
                rows[direction].append(group)
    result={}
    for axis,values in rows.items():
        fixed=native_parent["orientation"][axis]
        need(len(values)==fixed["cells"],"Common support changed")
        array=np.array(values)
        excess=array[:,:,0]
        ratio=array[:,:,2]
        p=lambda value: np.percentile(value,[10,50,90],axis=0).tolist()
        need(abs(float(np.median(excess[:,0]))-fixed["sameCellsUnmaskedExcessVarianceP10P50P90Dn2"][1])<1e-10
             and abs(float(np.median(excess[:,3]))-fixed["excessVarianceP10P50P90Dn2"][1])<1e-10,
             "Existing all-pixel or DQ-zero calculation differs")
        count=excess.shape[0]
        by_mode={}
        for i,name in enumerate(MODES):
            by_mode[name]=dict(excessDn2P10P50P90=p(excess[:,i]),ratioToNominalShotP10P50P90=p(ratio[:,i]),
                               positiveExcessCells=int((excess[:,i]>0).sum()))
        result[axis]=dict(cells=count,passes=by_mode,
                          sourceBitsReductionWithOtherBitsRetainedDn2=p(excess[:,0]-excess[:,1]),
                          sourceBitsReductionWithOtherBitsRejectedDn2=p(excess[:,2]-excess[:,3]),
                          otherBitsReductionWithSourceBitsRetainedDn2=p(excess[:,0]-excess[:,2]),
                          otherBitsReductionWithSourceBitsRejectedDn2=p(excess[:,1]-excess[:,3]),
                          nonadditivityDn2=p(excess[:,0]-excess[:,1]-excess[:,2]+excess[:,3]))
    return dict(pairedSkyCells=len(cached),selectedPixelFractionP10P50P90ByMode=dict(
        zip(MODES,np.percentile(np.array(cached),[10,50,90],axis=0).T.tolist(),strict=True)),
        orientation=result)


def main(output,fits,WCS,np):
    verified={name:read(PARENT/name,sha) for name,sha in PINS.items()}
    manifest=json.loads(verified["inputs.json"])["images"]
    original=json.loads(verified["riscontro-v2.json"])
    need(original["maskManifestSha256"]==PINS["inputs.json"] and original["nativeExecutions"]==0 and
         original["scientificClosures"]==0,"Parent report scope differs")
    api=runpy.run_path(str(PARENT/"misura.py"))
    paths={}
    for label,(relative,sha) in api["PINS"].items():
        paths[label]=BASE/relative
        read(paths[label],sha)
    sources={(row["ref"],row["ccd"]):row for row in json.loads(
        read(paths["rawSources"],api["PINS"]["rawSources"][1]))["raw"]}
    loaders=[runpy.run_path(str(paths[key])) for key in ("rawLoader","noiseLoader","wcs")]
    cuts=api["science_cutouts"]()
    test_masks(np)
    reports=[]
    for previous in original["results"]:
        ccd=previous["ccd"]
        prepared=[]
        for mask in manifest:
            if mask["ccd"]==ccd:
                key=mask["ref"],ccd
                pose=api["setup"](mask,sources[key],cuts[key],loaders,fits,WCS,np)
                raw=read(api["DATA"]/mask["file"],mask["sha256"])
                pose["dq"],_=api["value_mask"](raw,*key,fits,np)
                prepared.append(pose)
        first,second=prepared
        need([p["identity"] for p in prepared]==previous["images"],"Orientation readback differs")
        reports.append(dict(ccd=ccd,**assess(first,second,api,loaders[1],previous,np)))
    result=dict(schema="BKL046_ZTF_RAW_DQ_SOURCE_OTHER_BITS_V1",sourceBitNumbers=[1,11],
                parentPins=PINS,bright=original["bright"],quiet=original["quiet"],results=reports,
                limitations=["Conditional mask comparison on identical cells, not attribution to a physical noise source.",
                             "The complementary selection rejects any other set bit, including unknown values.",
                             "The existing first-order quantization and nominal-gain approximations are inherited."],
                physicalCauseEstablished=False,scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    need(np.__version__=="2.3.5" and astropy.__version__=="7.2.0","Scientific runtime differs")
    main(Path(sys.argv[1]),fits,WCS,np)
