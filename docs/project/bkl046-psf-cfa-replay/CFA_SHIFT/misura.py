"""Replay geometric coverages using observed rather than affine stellar shifts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

plan_path, coverage, weights, capture, stellar, green, wheel, vc, deps, output = map(Path,sys.argv[1:])
raw=plan_path.read_bytes()
plan=json.loads(raw)


def checked(path,pin):
    blob=path.read_bytes()
    assert sha256(blob).hexdigest()==pin,path
    return blob


text=checked(coverage/"test_coverage.py",plan["historicalCodeSha256"]).decode("utf-8-sig")
old=json.loads(checked(coverage/"riscontro.json",plan["historicalReportSha256"]))
nom=json.loads(checked(weights,plan["weightsReportSha256"]))


def patch(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)


patch('root,capture,prior,prior_green,wheel,vc,deps,out=map(Path,sys.argv[1:])',
      'root,capture,prior,prior_green,wheel,vc,deps,out=COVERAGE,CAPTURE,STELLAR,GREEN,WHEEL,VC,DEPS,None')
patch('offsets={}\nrows=[]','offsets={}\nobserved={}\nrows=[]')
patch('''            for key,xy_shift in zip(keep,expected,strict=True):
                offsets.setdefault(key,[[],[]])[(index-1)%2].append(xy_shift.tolist())''',
      '''            for key,xy_shift,actual in zip(keep,expected,observation-q,strict=True):
                half=(index-1)%2
                offsets.setdefault(key,[[],[]])[half].append(xy_shift.tolist())
                observed.setdefault(key,[[],[]])[half].append(dict(pose=index,shift=actual.tolist(),
                    residual=(actual-xy_shift).tolist()))''')
text=text[:text.index("count_rows=[]")]
scope=dict(COVERAGE=coverage,CAPTURE=capture,STELLAR=stellar,GREEN=green,WHEEL=wheel,VC=vc,DEPS=deps)
exec(compile(text,"pinned_green_coverage_replay.py","exec"),scope)
np=scope["np"]
sites=scope["sites"]
eligible=scope["eligible"]
observed=scope["observed"]
widths=scope["p"]["dropWidths"]
assert len(eligible)==old["eligibleStars"]==nom["eligibleStars"]==72
assert sum(len(row["testOrdinals"]) for row in scope["rows"])==2070
assert all(row["status"]=="evaluated" for row in scope["rows"])


def half_support(shifts, width):
    centers=sites[None,:,None,:]-np.asarray(shifts)[:,None,None,:]
    separation=np.abs((sites[None,None,:,:]-centers+1)%2-1)
    w=np.prod(np.clip((1+width)/2-separation,0,width),axis=-1)
    np.testing.assert_allclose(w.sum(axis=-1),width**2,atol=2e-12,rtol=0)
    count=(w>1e-12).sum(axis=0)
    total=w.sum(axis=0)
    sum_sq=(w*w).sum(axis=0)
    n_eff=np.divide(total*total,sum_sq,out=np.zeros_like(total),where=sum_sq>0)
    max_share=np.divide(w.max(axis=0),total,out=np.zeros_like(total),where=total>0)
    assert np.all(n_eff <= count+1e-10)
    return dict(n=float(n_eff.min()),positive=int(count.min()),maxShare=float(max_share.max()))


results=[]
for prev,weight in zip(old["rows"],nom["rows"],strict=True):
    key=prev["referenceOrdinal"]
    assert key==weight["ordinal"] and eligible[key]==prev["shiftsByHalf"]
    samples=observed[key]
    assert [len(h) for h in samples]==prev["matchedPerHalf"]
    items={}
    for width in widths:
        nominal=[half_support(s,width) for s in eligible[key]]
        empirical=[half_support([r["shift"] for r in h],width) for h in samples]
        prior,=[r for r in weight["properties"] if r["width"]==width and r["radius"]==0]
        np.testing.assert_allclose(min(r["n"] for r in nominal),prior["minNominalEffectiveCount"],atol=1e-12,rtol=0)
        assert min(r["positive"] for r in nominal)==prior["minPositiveCount"]
        np.testing.assert_allclose(max(r["maxShare"] for r in nominal),prior["maximumNominalSingleExposureWeightShare"],atol=1e-12,rtol=0)
        items[str(width)]=dict(nominal=nominal,observed=empirical)
    results.append(dict(referenceOrdinal=key,perWidth=items,observationsByHalf=samples))
metrics=[]
for w in widths:
    base,measured=([r["perWidth"][str(w)][k] for r in results] for k in ("nominal","observed"))
    a=np.asarray([min(h["n"] for h in halves) for halves in base])
    b=np.asarray([min(h["n"] for h in halves) for halves in measured])
    qualifies=lambda value: value>=2-1e-12
    before,after=qualifies(a),qualifies(b)
    metrics.append(dict(width=w,nominalSufficient=int(before.sum()),observedSufficient=int(after.sum()),
                        lost=int((before&~after).sum()),gained=int((~before&after).sum()),
                        observedEmpty=int(sum(min(h["positive"] for h in halves)==0 for halves in measured)),
                        nominalEmpty=int(sum(min(h["positive"] for h in halves)==0 for halves in base)),
                        medianNominalWorst=float(np.median(a)),medianObservedWorst=float(np.median(b))))
report=dict(schema=plan["schema"],protocolSha256=sha256(raw).hexdigest(),stars=len(results),poses=38,
            eligibleAssociations=sum(len(h) for r in results for h in r["observationsByHalf"]),
            predictiveNativeWeightsVerified=False,results=results,summary=metrics,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
    f.write("\n")
print(json.dumps(metrics))
