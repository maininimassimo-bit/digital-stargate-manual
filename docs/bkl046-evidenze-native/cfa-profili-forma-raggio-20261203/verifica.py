"""Measure profile differences after matching the RMS radius on two CFA series."""
from hashlib import sha256
import json
from pathlib import Path
import sys

field=sys.argv[1]
folder=Path(sys.argv[2])
width_source=Path(sys.argv[3])
args=[Path(value) for value in sys.argv[4:]]
assert args[0]==folder
output=args[-1]

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

spec={
    "M8-M20":("match_resolution.py",
              "8f0bb81b73bcd8fa6125c402cee7255c964c2066389836f6a58d3e40c6f77719",
              "6b0af19c12ba9719eb0fb9fc5320b66fac1bbad790593559e7e49b40d96a87f3"),
    "IC1805":("match_heart_radius.py",
              "b5c440a116b84fac9acaa294ba7bcd6eb250957ff5a032954e03ad29c0351814",
              "b0a7b9c3ffdd72d8127c6d741243791275083ccc0d811885a1711c90b96c76e4"),
}
name, program_pin, report_pin=spec[field]
src=folder/name
ref=pinned(folder/"riscontro.json",report_pin)
assert ref==(folder/"replay-H.json").read_bytes()
raw=pinned(src,program_pin).decode()
reference=json.loads(pinned(width_source,spec["M8-M20"][2]))
widths={key:value["sigmaPx"] for key,value in reference["results"].items()}
head, stop, _=raw.partition('with out.open("xb") as f:')
assert stop
needle='        fits_by_method.append(min(sigmas,key=objective))'
assert head.count(needle)==1
head=head.replace(needle,'        fits_by_method.append(frozen_widths[label][m])')
needle='                differences[m].append(shift)'
assert head.count(needle)==1
head=head.replace(needle,needle+"\n"+
    "                captures.append(measure_shape(chosen,z[j,c,2,cal_index],j,c,m,label,cal_index))")
captures=[]
scope={"__file__":str(src),"captures":captures,"frozen_widths":widths}

def measure_shape(chosen, target, j, c, method, label, calibration):
    np=scope["np"]
    mask=scope["full_common"][j,c]
    ap=scope["aperture_masks"][j]&mask
    ann=scope["annulus_masks"][j]&mask
    center=scope["xy"][j]-scope["center_grid"][j]
    xx=scope["pp"][ap]-center[0]
    yy=scope["qq"][ap]-center[1]
    xy=np.column_stack((xx,yy))
    rr=xx*xx+yy*yy

    def normalized(image):
        data=np.maximum(image[ap]-np.median(image[ann]),0)
        assert np.isfinite(data).all() and data.sum()>0
        return data/data.sum()

    def metrics(weight):
        centroid=weight@xy
        vectors=xy-centroid
        moment=(vectors.T*weight)@vectors
        eigen=np.linalg.eigvalsh(moment)
        assert np.all(eigen>0)
        return dict(energy=[float(weight[rr<=radius**2].sum()) for radius in (2,4)],
                    axisRatio=float(np.sqrt(eigen[0]/eigen[1])),centroid=centroid)

    a,b=normalized(chosen),normalized(target)
    aa,bb=metrics(a),metrics(b)
    return dict(star=scope["ids"][j],parity=label,calibration=calibration,
                method=("drop1Matched","drop07Matched")[method],
                radiusRelative=float(np.sqrt((a@rr)/(b@rr))-1),
                energyDifference=[x-y for x,y in zip(aa["energy"],bb["energy"],strict=True)],
                axisRatioDifference=aa["axisRatio"]-bb["axisRatio"],
                centroidDifference=float(np.linalg.norm(aa["centroid"]-bb["centroid"])),
                profileTotalVariation=float(np.abs(a-b).sum()/2),pixels=int(ap.sum()))

scope["measure_shape"]=measure_shape
old=sys.argv
try:
    sys.argv=[str(value) for value in (src,*args)]
    exec(compile(head,str(src),"exec"),scope)
finally:
    sys.argv=old
assert json.loads(json.dumps(scope["report"]))==json.loads(ref)
np=scope["np"]
summary=[]
for label in scope["labels"]:
    for method in ("drop1Matched","drop07Matched"):
        for cal in (0,1):
            values=[a for a in captures if (a["parity"],a["method"],a["calibration"])==(label,method,cal)]
            p90=lambda v: float(np.quantile(v,.9))
            summary.append(dict(parity=label,method=method,calibration=cal,stars=len(values),
                                radiusP90=p90([abs(a["radiusRelative"]) for a in values]),
                                energy2P90=p90([abs(a["energyDifference"][0]) for a in values]),
                                energy4P90=p90([abs(a["energyDifference"][1]) for a in values]),
                                axisRatioP90=p90([abs(a["axisRatioDifference"]) for a in values]),
                                centroidPxP90=p90([a["centroidDifference"] for a in values]),
                                profileTotalVariationP90=p90([a["profileTotalVariation"] for a in values])))
with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(dict(schema="BKL046_CFA_SHAPE_AT_MATCHED_RADIUS_V1",field=field,rows=captures,summary=summary,
                   originalExactlyReplayed=True,fullPsfQualified=False,positiveClip=True,
                   singleNativePixelScale=True,nativeExecutions=0),
              f,sort_keys=True,indent=2,allow_nan=False)
    f.write("\n")
