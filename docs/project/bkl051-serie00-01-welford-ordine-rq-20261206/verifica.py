"""Reproduce the two historical series in the input order recorded by RQ."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import runpy
import sys

import numpy as np

ORACLE="a1129a649b6d67b6a5c5000d601d4c1dceeca5b13b3d40cef7247a7771f0b316"
SOURCES={
    "00": ("calibration-r6-completed-evidence-review-20261027-r1",
           "b556e5d126e41eb108043021ab4c33408888f6fd2326439f9ce0800bdd1e73f1",
           "independent-calibration-completed-evidence-reviews-20261027-r1",
           "d91b42e665b41e5f7e1d0e0464dab2013b6531ca7de4b9c65e92fe5cba9cf04d",
           "61220eaceecf4cb7280adae17b64408c54877c34f99a41c0d9b13674f446eeca"),
    "01": ("calibration-flat01-completed-evidence-review-20261027-r1",
           "5aa623ad7fd8cb3ab256596c0de394d2721785c95863e17322b7364a522c7054",
           "independent-calibration-flat01-completed-evidence-reviews-20261027-r1",
           "8ce3909c4e8ba00f0a41061b2a1932551ba31b5f9bca7ae877de41790664d60c",
           "7e864f247f5c8bb0ae5a93e32bb5986e3e9e6a95e0f9861b7a29010f8a1bc56a"),
}
METRICS=("maximumMeanAbsoluteError","maximumVarianceAbsoluteError",
         "maximumMeanBudgetRatio","maximumVarianceBudgetRatio")


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw


def parameters(root,series,oracle):
    manifest_dir,manifest_hash,review_dir,rq_hash,report_hash=SOURCES[series]
    manifest=json.loads(pinned(root/"work"/manifest_dir/"MANIFEST-SHA256.json",manifest_hash))
    review=root/"work"/review_dir/"rq"
    rq=json.loads(pinned(review/"NUMERIC-REPLAY.json",rq_hash))
    formal=json.loads(pinned(review/"RQ-REPORT.json",report_hash))
    assert not rq["scientificAcceptance"] and not formal["scientificAcceptance"]
    published=next(p for p in formal["evidencePins"] if p["path"].replace("\\","/").endswith("/NUMERIC-REPLAY.json"))
    assert published["sha256"]==rq_hash
    frames=[]
    receipts=[]
    for row in rq["sourceDescriptors"]:
        raw_digest=row["pin"]["fullSha256"]
        refs=[r for r in manifest if r["sha256"]==raw_digest and "/sources/" in r["path"] and r["path"].endswith(".xisf")]
        assert len(refs)==1
        ref=refs[0]
        address=PurePosixPath(ref["path"]).relative_to("G:/DigitalStarGate/BKL051")
        assert ".." not in address.parts
        payload=pinned(root.joinpath(*address.parts),raw_digest)
        assert len(payload)==ref["byteLength"]
        binding=row["pin"]
        assert sha256(payload[:binding["headerByteLength"]]).hexdigest()==binding["headerSha256"]
        values,extent=oracle["decode"](payload,"UInt16")
        assert extent==(binding["attachmentOffset"],binding["attachmentByteLength"])
        assert sha256(values).hexdigest()==binding["payloadSha256"]==row["descriptor"]["payloadSha256"]
        frames.append(values)
        receipts.append(dict(inputRef=row["inputRef"],fullSha256=raw_digest,payloadSha256=binding["payloadSha256"]))
    assert len(frames)==len({r["inputRef"] for r in receipts})==rq["inputFrames"]==10
    return frames,receipts,rq


def welford(samples):
    mean=np.zeros(samples.shape[1])
    m2=np.zeros(samples.shape[1])
    for n,frame in enumerate(samples,1):
        delta=frame-mean
        mean+=delta/n
        m2+=delta*(frame-mean)
    return mean,m2/(len(samples)-1)


def measure(root,series,oracle,directory,readback):
    frames,receipts,rq=parameters(root,series,oracle)
    n=len(frames)
    total=oracle["PIXELS"]
    maximum=oracle["MAX_ADU"]
    eps=sys.float_info.epsilon
    now={mode:np.zeros(4) for mode in ("reciprocal","division")}
    map_hashes={mode:{name:sha256() for name in ("mean","variance")} for mode in now}
    differences=dict(mean=0,variance=0)
    with ExitStack() as stack:
        output={name:stack.enter_context((directory/f"{series}-{name}.f64le").open("rb" if readback else "xb"))
                for name in ("mean","variance")}
        for lo in range(0,total,262144):
            hi=min(lo+262144,total)
            raw=np.stack([f[lo:hi] for f in frames]).astype(np.int64)
            sums=raw.sum(axis=0)
            numerator=n*(raw*raw).sum(axis=0)-sums*sums
            assert np.all(numerator>=0) and np.all(numerator<2**53)
            rat_mean=sums/(n*maximum)
            rat_var=numerator/(n*(n-1)*maximum**2)
            mtol=32*n*eps*np.maximum(abs(rat_mean),1/maximum)
            vtol=512*n*eps*(rat_var+abs(rat_mean)*np.sqrt(rat_var)+eps*rat_mean**2+1/maximum**2)
            runs=dict(reciprocal=welford(raw*(1.0/maximum)),division=welford(raw/maximum))
            for mode,(mean,var) in runs.items():
                m=abs(mean-rat_mean)
                v=abs(var-rat_var)
                now[mode]=np.maximum(now[mode],(m.max(),v.max(),(m/mtol).max(),(v/vtol).max()))
                for name,result in zip(("mean","variance"),(mean,var),strict=True):
                    bits=result.astype("<f8",copy=False).tobytes()
                    map_hashes[mode][name].update(bits)
                    if mode=="reciprocal":
                        if readback:
                            if output[name].read(len(bits))!=bits:
                                raise ValueError("Recreated payload readback differs")
                        else:
                            output[name].write(bits)
            for i,name in enumerate(("mean","variance")):
                differences[name]+=int(np.count_nonzero(runs["reciprocal"][i]!=runs["division"][i]))
        if readback:
            assert all(not f.read(1) for f in output.values())
    original={key:rq[key] for key in METRICS}
    results={}
    for mode,candidate in now.items():
        stats=dict(zip(METRICS,map(float,candidate),strict=True))
        results[mode]=dict(measuredMetrics=stats,documentedMetricsIdentical=sum(stats[k]==original[k] for k in METRICS),
                           payloadSha256={kind:digest.hexdigest() for kind,digest in map_hashes[mode].items()})
    return dict(series=series,reviewEvidenceSha256=SOURCES[series][3],sourceOrder=receipts,
                historicDocumentedMetrics=original,binary64Comparison=results,
                normalizationVariantsDifferingValues=differences,payloadValuesEach=total,
                historicNativeXisfDirectlyCompared=False)


def main(root,directory,report,mode):
    script=root/"work/BKL051-F06-ricostruzione-mappe-interi-20261206/verifica.py"
    pinned(script,ORACLE)
    assert mode in ("write","readback")
    if mode=="write":
        directory.mkdir()
    oracle=runpy.run_path(str(script))
    rows=[measure(root,series,oracle,directory,mode=="readback") for series in SOURCES]
    results=dict(schema="BKL051_CAL_00_01_REVIEW_ORDER_WELFORD_V1",sourceFrames=20,
                 reconstructedPayloadValues=4*oracle["PIXELS"],physicallyQualified=False,
                 historicalCompleteXisfRecovered=False,series=rows)
    with report.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(results,indent=2,allow_nan=False)+"\n")
    print(json.dumps({row["series"]:row["binary64Comparison"] for row in rows}))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:4]),sys.argv[4])
