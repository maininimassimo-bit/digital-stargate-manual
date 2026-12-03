"""Replay the matched-radius CFA experiment and test spatial sensitivity on held-out stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys

historical, capture, stars, green, support, base, wheel, vc, runtime, transferred, output=map(Path,sys.argv[1:])

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

src=historical/"match_heart_radius.py"
ref=pinned(historical/"riscontro.json","b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4")
assert ref==(historical/"replay-H.json").read_bytes()
raw=pinned(src,"b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814").decode()
pinned(historical/"protocollo.json","5a7a70de8961877c3822ceb55666608fa68223f0a9209638e05d57547dc6024c")
head, sentry, _=raw.partition('with out.open("xb") as f:')
assert sentry
edits={
    '                differences[m].append(shift)':
         '                regional_radius_samples.setdefault((label,cal_index,j),[]).append(shift)',
    '                    collection.append(sample)':
         '                    captured.setdefault((label,cal_index,j,x,y),[]).append(sample.copy())',
}
for needle,add in edits.items():
    assert head.count(needle)==1
    head=head.replace(needle,needle+"\n"+add)
needle='        fits_by_method.append(min(sigmas,key=objective))'
assert head.count(needle)==1
head=head.replace(needle,'        fits_by_method.append(widths_from_m8[label][m])')
source=json.loads(pinned(transferred,"6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"))
widths_from_m8={key:value["sigmaPx"] for key,value in source["results"].items()}
captured={}
radii={}
scope={"__file__":str(src),"captured":captured,"regional_radius_samples":radii,"widths_from_m8":widths_from_m8}
saved=sys.argv
try:
    sys.argv=[str(value) for value in (src,historical,capture,stars,green,support,base,wheel,vc,runtime,output)]
    exec(compile(head,str(src),"exec"),scope)
finally:
    sys.argv=saved
assert json.loads(json.dumps(scope["report"]))==json.loads(ref)
np, ids, xy, weights, statistic, p=(scope[key] for key in ("np","ids","xy","weights","contrast_statistics","p"))
assert all(len(value)==5 for value in captured.values()) and all(len(value)==2 for value in radii.values())
mx,my=np.median(xy,axis=0)
location={index:("E" if x>=mx else "W")+("+" if y>=my else "-") for index,(x,y) in enumerate(xy)}
rows=[]
for parity in scope["labels"]:
    for cal in (0,1):
        radius_source={j:value for (label,k,j),value in radii.items() if label==parity and k==cal}
        window_source=[(j,value) for (label,k,j,_,_),value in captured.items() if label==parity and k==cal]
        for region in ("ALL",*sorted(set(location.values()))):
            modes=("all",) if region=="ALL" else ("omit","only")
            for mode in modes:
                match=lambda j: mode=="all" or ((location[j]==region)==(mode=="only"))
                selection=[(j,value) for j,value in window_source if match(j)]
                tracks=len({j for j,_ in selection})
                shifts=[value for j,value in radius_source.items() if match(j)]
                row=dict(parity=parity,calibration=cal,region=region,selection=mode,
                         windows=len(selection),tracks=tracks)
                rows.append(row)
                if tracks<4 or len(selection)<20 or len(shifts)<4:
                    row["state"]="INSUFFICIENT_REGIONAL_SUPPORT"
                    continue
                radii_array=np.asarray(shifts)
                row["radiusP90Pct"]=(100*np.quantile(abs(radii_array),.9,axis=0)).tolist()
                row["radiusMedianPct"]=(100*np.median(radii_array,axis=0)).tolist()
                row["radiusCriterionPassed"]=[
                    abs(m)<=100*p["medianRadiusTolerance"] and q<=100*p["p90RadiusTolerance"]
                    for m,q in zip(row["radiusMedianPct"],row["radiusP90Pct"],strict=True)]
                data=np.asarray([value for _,value in selection])
                row["state"]="EVALUATED"
                row["sides"]={}
                for side in p["coreSides"]:
                    stats=[statistic(data[:,i,:],weights(side)) for i in range(5)]
                    sd=[a["apertureStdAdu"] for a in stats]
                    row["sides"][side]=dict(std=sd,bilinearToMatched=[sd[2]/sd[3],sd[2]/sd[4]])
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(dict(schema="BKL046_IC1805_TRANSFERRED_CFA_MATCHED_RADIUS_REGIONAL_V1",
                   originalReportExactlyReplayed=True,rows=rows,methods=scope["report"]["methods"],
                   importedM8KernelWidths=True,kernelWidths=widths_from_m8,fieldIndependentOfM8=True,
                   independentScientificValidation=False,missingMatchedDarkFlat=True,outsideRegistrationTolerance=True,
                   fullPsfEquivalenceQualified=False,nativeExecutions=0),
              f,sort_keys=True,indent=2,allow_nan=False)
    f.write("\n")
