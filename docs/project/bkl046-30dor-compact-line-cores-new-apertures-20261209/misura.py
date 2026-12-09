"""Look for new compact line cores near the geometry-selected 30 Dor apertures."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent
PLAN="6d35f6fc1b7919ac313e6a28165693929a5d08c6dd3407985f01e2f9d16ee097"


def checked(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(source,old,new):
    if source.count(old)!=1:
        raise ValueError(f"Frozen boundary differs: {old}")
    return source.replace(old,new)


def main(archive,runtime,scipy,geometry,output):
    plan=json.loads(checked(ROOT/"protocollo.json",PLAN))
    archived=archive/"BKL046-30Dor-nuclei-emissione-appaiati-20261204"
    old=archived/"verifica.py"
    source,mark,_=checked(old,plan["originalEngineSha256"]).decode().partition("\n# Centred injected profile")
    if not mark:
        raise ValueError("Frozen estimator partition missing")
    old_report=json.loads(checked(archived/"riscontro.json",plan["originalReportSha256"]))
    area=json.loads(checked(geometry,plan["geometrySha256"]))
    centers=json.loads(checked(archive/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"riscontro.json",plan["centersSha256"]))
    expanded=archive/"BKL046-30Dor-MUSE-PSF-continuo-appaiata-20261204"/"campo-esteso"
    checked(expanded/"acquisizione.json",plan["expandedMuseManifestSha256"])
    source=once(source,'series=archive/"BKL046-30Dor-MUSE-ritagli-replica-20261203"','series=expanded')
    source=once(source,'a_pin="a515b5849f63efe30c099d5742453e6d931dcd6e0c16628b11c80bf98efd9e1a"',
                f'a_pin={plan["expandedMuseManifestSha256"]!r}')
    source=once(source,'if focus_dist>13. or float(np.min(point.separation(gaia).arcsec))<.8:',
                'if (focus_dist>new_radius or point.separation(previous_focus).arcsec<=exclude_center\n'
                '                or np.min(point.separation(old_sky).arcsec)<exclude_old\n'
                '                or float(np.min(point.separation(gaia).arcsec))<.8):')
    scope=dict(__file__=str(old),__name__="new_aperture_line_core",
               expanded=expanded,new_radius=plan["focusRadiusArcsec"],
               exclude_center=plan["excludePreviousCenterArcsec"],exclude_old=plan["excludePreviousCandidateArcsec"])
    args=sys.argv
    try:
        sys.argv=[str(old),str(ROOT),str(archive),str(runtime),str(scipy)]
        exec(compile(source,str(old),"exec"),scope)
    finally:
        sys.argv=args
    sky=scope["SkyCoord"]; u=scope["u"]; np=scope["np"]
    lost=[r for group in old_report["results"] for r in group["rows"]]
    if len(lost)!=23:
        raise ValueError("Previous discovery roster differs")
    scope.update(previous_focus=scope["focus"],
                 old_sky=sky([r["raDeg"] for r in lost],[r["decDeg"] for r in lost],unit="deg"))
    rows=[]
    for group in ("WFC3DeMCELS/3","WFC3DeMCELS/5"):
        index=area["selected"][group]["candidate"]
        pixel,dx,dy,_,_=area["candidates"][index]
        point,=[row for row in centers["rows"] if row["musePixel"]==pixel]
        center=sky(point["ra"],point["dec"],unit="deg")
        focus=sky(lon=dx*u.arcsec,lat=dy*u.arcsec,frame=center.skyoffset_frame()).icrs
        scope["focus"]=focus
        for first,held in (("A818","A785"),("C003","C037")):
            candidates=scope["discover"](scope["maps"][first])
            labels=(first,held,*scope["tile_names"])
            for p,score,offset in candidates:
                metrics={k:scope["estimate"](scope["maps"][k],p) for k in labels}
                separated=None
                accepted=all(m["status"]=="accepted" for m in metrics.values())
                if accepted:
                    centers_fit=sky([m["raDeg"] for m in metrics.values()],
                                    [m["decDeg"] for m in metrics.values()],unit="deg")
                    separated=float(np.max(centers_fit[:,None].separation(centers_fit[None,:]).arcsec))
                    accepted=separated<=plan["maximumFittedCenterSeparationArcsec"]
                rows.append(dict(aperture=group,candidateIndex=index,discovery=first,heldOutMuse=held,
                                 raDeg=float(p.ra.deg),decDeg=float(p.dec.deg),score=score,focusOffsetArcsec=offset,
                                 oldFocusOffsetArcsec=float(p.separation(scope["previous_focus"]).arcsec),
                                 closestPriorArcsec=float(np.min(p.separation(scope["old_sky"]).arcsec)),
                                 measures=metrics,fittedCenterSeparationArcsec=separated,acceptedAll=accepted))
    status={}
    for group in ("WFC3DeMCELS/3","WFC3DeMCELS/5"):
        for first in ("A818","C003"):
            chosen=[r for r in rows if r["aperture"]==group and r["discovery"]==first]
            status[group+"/"+first]=dict(candidates=len(chosen),acceptedAll=sum(r["acceptedAll"] for r in chosen),
                                         states={k:dict(Counter(r["measures"][k]["status"] for r in chosen))
                                                 for k in (chosen[0]["measures"] if chosen else ())})
    result=dict(schema=plan["schema"],planSha256=PLAN,oldRosterExcluded=23,
                originalFitReused=True,distinctApertures=2,summary=status,rows=rows,
                commonPSFQualified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
