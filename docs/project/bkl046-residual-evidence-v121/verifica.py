"""Check the replayed narrow baseline and compare the nested training solutions."""
from hashlib import sha256
import json
from math import fsum,hypot,isclose
from pathlib import Path
from statistics import median
import sys


def pin(raw):
    return sha256(raw).hexdigest()


def load(root,sub):
    rr=(root/sub/"riepilogo.json").read_bytes()
    pp=(root/sub/"predizioni.json").read_bytes()
    report=json.loads(rr)
    assert report["detailsSha256"]==pin(pp)
    assert report["selectedExposures"]==20 and report["visits"]==4
    return report,json.loads(pp),pin(rr)


def main(root,previous,apertures,astrometry):
    design=json.loads((root/"disegno.json").read_bytes())
    published,published_pred,baseline_pin=load(previous,"")
    assert baseline_pin==design["sourceReportSha256"]
    narrow,narrow_pred,narrow_pin=load(root,"narrow")
    expanded,expanded_pred,expanded_pin=load(root,"expanded")
    assert published_pred==narrow_pred and published["byBand"]==narrow["byBand"]
    assert expanded["protocolSha256"]!=narrow["protocolSha256"]
    assert narrow["protocolSha256"]==pin((root/"narrow"/"protocollo.json").read_bytes())
    assert expanded["protocolSha256"]==pin((root/"expanded"/"protocollo.json").read_bytes())
    checks=[]
    evidence=zip(published["rows"],narrow["rows"],expanded["rows"],narrow_pred,expanded_pred,strict=True)
    for archived,old,new,small,wide in evidence:
        assert archived["file"]==old["file"]==new["file"]==small["file"]==wide["file"]
        assert small["observedWingElectrons"]==wide["observedWingElectrons"]
        assert old["calSpecRate"]==new["calSpecRate"]==archived["calSpecRate"]
        out=dict(file=old["file"],band=old["band"],visit=old["visit"])
        for mode in ("circular","elliptic"):
            a,b=old[mode],new[mode]
            assert archived[mode]=={k:v for k,v in a.items() if k!="trainingWeightedResidual"}
            assert b["trainingWeightedResidual"]<=a["trainingWeightedResidual"]+1e-10*max(
                1,a["trainingWeightedResidual"])
            for row,pred in ((a,small),(b,wide)):
                ratio=fsum(pred[mode]["predictedWingElectrons"])/fsum(pred["observedWingElectrons"])-1
                assert isclose(ratio,row["relativeWingFluxError"],abs_tol=1e-12,rel_tol=0)
                assert isclose(row["totalRate"]/old["calSpecRate"]-1,row["relativeTotalToCalSpec"],
                               abs_tol=1e-12,rel_tol=0)
            p0,p1=(max(abs(x) for x in part[mode]["psf"][-2:]) for part in (small,wide))
            out[mode]=dict(oldBoundary=p0==.5,expandedBoundary=p1==1.5,selectedOutsideNarrow=p1>.5,
                trainingImproved=b["trainingWeightedResidual"]<a["trainingWeightedResidual"]-1e-10,
                narrowWing=a["relativeWingFluxError"],expandedWing=b["relativeWingFluxError"],
                narrowCalSpec=a["relativeTotalToCalSpec"],expandedCalSpec=b["relativeTotalToCalSpec"])
        checks.append(out)
    by_band={}
    for band in ("F438W","F606W","F814W"):
        sample=[row for row in checks if row["band"]==band]
        by_band[band]=dict(n=len(sample))
        for mode in ("circular","elliptic"):
            rows=[row[mode] for row in sample]
            stats={key:sum(r[key] for r in rows) for key in
                   ("oldBoundary","expandedBoundary","selectedOutsideNarrow","trainingImproved")}
            stats.update({key+"MedianAbs":median(abs(r[key]) for r in rows) for key in
                   ("narrowWing","expandedWing","narrowCalSpec","expandedCalSpec")})
            by_band[band][mode]=stats
    aperture_data=apertures.read_bytes()
    astrometry_data=astrometry.read_bytes()
    assert pin(aperture_data)=="5408d94a2a530b111fd2953cd1789b8f3a6f69a2ae6fe8a4266cacc221b9e4ab"
    assert pin(astrometry_data)=="a72e762d9ced11cdbdd9980eac932b8a3175ff87533fdeb9326455288b53e117"
    image_centers={row["file"]:row["center"] for row in json.loads(aperture_data)["rows"] if "center" in row}
    gaia_seeds={row["file"]:row["gaiaSeed"] for row in json.loads(astrometry_data)["rows"]}
    offsets=[]
    for row in checks:
        key=row["file"]
        xy=image_centers[key]
        reference=gaia_seeds[key]
        radial=hypot(xy[0]-reference[0],xy[1]-reference[1])
        offsets.append(radial)
    assert len(offsets)==20
    gaia=dict(seedToArchivedMeasuredCenterMinimumPx=min(offsets),
              seedToArchivedMeasuredCenterMaximumPx=max(offsets),
              seedToArchivedMeasuredCenterMedianPx=median(offsets),
              seedsOutsideExpandedSquare=sum(x>1.5*(2**.5) for x in offsets),
              validatesAbsoluteCentroid=False)
    result=dict(schema="BKL046_GD153_CENTER_BOUND_CHECK_V1",baselineSha256=baseline_pin,
                narrowSha256=narrow_pin,expandedSha256=expanded_pin,rows=checks,byBand=by_band,
                gaiaSeedDiagnostic=gaia,sameAperturesAndCalSpec=True,narrowReplayVerified=True,absoluteCenterTruth=False,
                scientificClosure=False,nativeExecutions=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (root/"verifica.json").open("xb") as out:
        out.write(data)
    print(pin(data),json.dumps(by_band))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
