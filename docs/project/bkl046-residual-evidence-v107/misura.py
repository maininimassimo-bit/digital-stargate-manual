"""Bounded stellar-aperture repeatability check on the frozen IGAPS application pairs."""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from math import sqrt
from pathlib import Path
from statistics import median
import sys

PLAN="23f84f77e335263efa2c6b0a29c10ecea3f6e88e7e8480f4645e2bd596d8db56"


def read(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("Unexpected input: "+path.name)
    return raw


def save(path, obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as out:
        out.write(raw)
    assert path.read_bytes()==raw


def project_near(row, coords, angular_cosine, np):
    return np.flatnonzero(coords @ coords[row] >= angular_cosine)


def vector(ra, dec, np):
    ra,dec=np.deg2rad(ra),np.deg2rad(dec)
    return np.stack([np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)],axis=-1)


def catalogue(raw, epoch, np):
    rows=list(csv.DictReader(io.StringIO(raw.decode())))
    cols=("ra","dec","pmra","pmdec","ref_epoch","phot_g_mean_mag")
    r,d,m,n,t,mag=np.array([[float(row[k]) if row[k] else np.nan for k in cols] for row in rows]).T
    propagate=np.isfinite(m+n+t)
    r[propagate]+=(epoch-t[propagate])*m[propagate]/(3.6e6*np.cos(np.deg2rad(d[propagate])))
    d[propagate]+=(epoch-t[propagate])*n[propagate]/3.6e6
    return rows,r,d,mag,propagate


def local_tiles(target, y, tiles, geometry, plan, np):
    band=y//plan["detectorBandPixels"]
    far=np.cos(np.deg2rad(plan["targetSeparationDegrees"]))
    spacing=np.cos(np.deg2rad(plan["calibratorSeparationDegrees"]))
    orders=geometry @ target
    kept=[]
    for idx in np.argsort(-orders, kind="stable"):
        if orders[idx]>far or abs(tiles[idx]["center"][1]//plan["detectorBandPixels"]-band)<=plan["adjacentBandsExcluded"]:
            continue
        if any(geometry[j] @ geometry[idx] > spacing for j in kept):
            continue
        kept.append(idx)
        if len(kept)==plan["calibrationTiles"]:
            break
    return [tiles[idx] for idx in kept]


def sky_plane_flux(patch, design, pinv, ring, aperture, np):
    coeff=pinv @ patch[ring]
    return float((patch[aperture]-design[aperture]@coeff).sum())


def load_helpers(base, pin, deps):
    file=base/"BKL046-IC1805-IGAPS-rumore-pose-appaiate-v1"/"misura.py"
    scope={"__name__":"igaps_application_helpers"}
    sys.argv.insert(1,str(deps))
    exec(compile(read(file,pin),str(file),"exec"),scope)
    return scope


def photometry(a, b, sky, helpers, dx, dy):
    np=helpers["np"]
    matches=[]
    for row, frame in enumerate(a):
        fx,fy=frame["wcs"].world_to_pixel(sky)
        if not np.isfinite(fx+fy):
            continue
        x,y=np.rint([fx,fy]).astype(int)
        gx,gy=x+dx,y+dy
        if gx.min() >= 0 and gy.min() >= 0 and gx.max() < frame["data"].shape[1] and gy.max() < frame["data"].shape[0]:
            matches.append((row,int(x),int(y),gx,gy))
    if len(matches)!=1:
        return "REFERENCE_GEOMETRY",None
    ix,x,y,gx,gy=matches[0]
    ref=a[ix]
    if not ref["good"][gy,gx].all():
        return "REFERENCE_QUALITY",None
    wcs=ref["wcs"].pixel_to_world(gx,gy)
    other=[]
    for frame in b:
        u,v=frame["wcs"].world_to_pixel(wcs)
        if helpers["inside"](u,v,frame["data"].shape):
            other.append((frame,u,v))
    if len(other)!=1:
        return "PARTNER_GEOMETRY",None
    peer,u,v=other[0]
    rolled=helpers["interpolate"](peer,u,v)
    if rolled is None:
        return "PARTNER_QUALITY",None
    return None,(ref["ccd"],x,y,ref["data"][gy,gx],rolled)


def score(rows):
    def metrics(key):
        q=[row["delta"]**2/row[key] for row in rows]
        return {"medianResidualSquaredOverVariance":median(q),"rmsZ":sqrt(sum(q)/len(q)),
                "fractionWithinOneSigma":sum(x<=1 for x in q)/len(q),
                "fractionWithinTwoSigma":sum(x<=4 for x in q)/len(q)}
    fractional=[abs(row["fluxA"]-row["fluxB"])/row["meanFlux"] for row in rows if row["meanFlux"]>0]
    return {"stars":len(rows),"positiveMeanFluxCount":len(fractional),
            "medianAbsoluteFractionalDifference":median(fractional) if fractional else None,
            "transferred":metrics("sourceVariance"),"local":metrics("localVariance")}


def main(root, base, deps):
    plan=json.loads(read(root/"protocollo.json",PLAN))
    survey=base/"BKL046-IGAPS-verifica-prospettica-v1"
    gaia=base/"BKL046-IGAPS-sensibilita-Gaia-v1"
    fields=json.loads(read(survey/"coorte-2013.json",plan["cohortSha256"]))["fields"]
    acquisition=json.loads(read(survey/"acquisizione.json",plan["acquisitionSha256"]))
    masked=json.loads(read(gaia/"misure-mascherate.json",plan["maskedTilesSha256"]))
    catalogues={r["field"]:r for r in json.loads(read(gaia/"cataloghi.json",plan["catalogSha256"]))}
    helpers=load_helpers(base,plan["pairMeasureSha256"],deps)
    helpers["MAP"]=survey
    np=helpers["np"]
    dy,dx=np.mgrid[-12:13,-12:13]
    design=np.stack([np.ones_like(dx),dx,dy],axis=-1)
    ring=(dx*dx+dy*dy>=8**2)&(dx*dx+dy*dy<=12**2)
    aperture=(abs(dx)<=3)&(abs(dy)<=3)
    assert aperture.sum()==49 and not (ring&aperture).any()
    pinv=np.linalg.pinv(design[ring])
    known_flux=4+dx*.5+dy*.25+aperture*11
    assert abs(sky_plane_flux(known_flux,design,pinv,ring,aperture,np)-539)<1e-8
    assert abs(sky_plane_flux(known_flux-aperture*11,design,pinv,ring,aperture,np))<1e-8
    isolation=np.cos(np.deg2rad(plan["candidateIsolationArcsec"]/3600))
    results=[]
    detailed={}
    for field in fields:
        label=field["family"]
        assert label in plan["fields"]
        a,b=field["runs"]
        refs,others=([helpers["load"](survey/"frames",row,acquisition["confidence"])
                      for row in acquisition["frames"] if row["run"]==run] for run in (a,b))
        assert len(refs)==len(others)==4
        date,={row["utc"] for row in field["files"] if row["run"]==a}
        epoch=helpers["Time"](date,format="isot",scale="utc").jyear
        cat,ra,dec,mag,proper=catalogue(read(gaia/(label+".csv"),catalogues[label]["sha256"]),epoch,np)
        coords=vector(ra,dec,np)
        stars=helpers["SkyCoord"](ra,dec,unit="deg")
        tiles=masked["fieldMeasurements"][label]["tiles"]
        geometry=vector(*np.array([tile["sky"] for tile in tiles]).T,np)
        matches=[row for row in masked["validation"] if row["field"]==label and row["side"]==7]
        source_variance,={row["prediction"]["source-normalized_cross"] for row in matches[0]["rows"]}
        assert source_variance>0
        counts=Counter()
        scored=[]
        for i,row in enumerate(cat):
            bucket=next((j for j,(lo,hi) in enumerate(plan["brightnessBins"]) if lo<=mag[i]<hi),None)
            if bucket is None:
                counts["MAGNITUDE"]+=1
                continue
            if not proper[i]:
                counts["PROPER_MOTION"]+=1
                continue
            if len(project_near(i,coords,isolation,np))!=1:
                counts["CATALOGUE_NEIGHBOR"]+=1
                continue
            reason,obs=photometry(refs,others,stars[i],helpers,dx,dy)
            if reason:
                counts[reason]+=1
                continue
            ccd,x,y,p,q=obs
            samples=local_tiles(coords[i],y,tiles,geometry,plan,np)
            if len(samples)!=plan["calibrationTiles"]:
                counts["LOCAL_CALIBRATORS"]+=1
                continue
            local=median(t["apertures"]["7"]["difference"] for t in samples)
            assert local>0
            left,right=(sky_plane_flux(patch,design,pinv,ring,aperture,np) for patch in (p,q))
            counts["ACCEPTED"]+=1
            scored.append(dict(sourceId=row["source_id"],ccd=ccd,x=x,y=y,gaiaG=float(mag[i]),bin=bucket,
                              fluxA=left,fluxB=right,delta=(left-right)/sqrt(2),meanFlux=(left+right)/2,
                              sourceVariance=source_variance,localVariance=local,
                              calibrators=[(t["ccd"],*t["center"]) for t in samples]))
        assert sum(counts.values())==len(cat)
        fieldscores=[]
        for j,magbin in enumerate(plan["brightnessBins"]):
            rows=[s for s in scored if s["bin"]==j]
            fieldscores.append({"gaiaG":magbin,**(score(rows) if rows else {"stars":0})})
        results.append(dict(field=label,runs=[a,b],selection=dict(counts),bins=fieldscores))
        detailed[label]=scored
        print(label,counts["ACCEPTED"],flush=True)
    save(root/"riscontro.json",detailed)
    save(root/"riepilogo.json",dict(schema=plan["schema"],axis=plan["axis"],protocolSha256=PLAN,
                                    fields=results,scientificClosure=False,pixInsightStarted=False))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
