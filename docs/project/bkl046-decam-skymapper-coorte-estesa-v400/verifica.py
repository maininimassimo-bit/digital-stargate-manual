from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import median
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import warnings

HERE=Path(__file__).parent
PLAN="ed372d4757634c9826a3dda888d382a80ee9313fbd1aee89dba14b415e56be9b"
A=HERE.parent/"BKL046-DECam-cromatico-g-r-v325"


def raw(path,pin):
    blob=path.read_bytes()
    if sha256(blob).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return blob


def load(path,pin):
    return json.loads(raw(path,pin))


def save(path,data):
    with path.open("xb") as file:
        file.write(data)


mode,out=sys.argv[1:]
assert mode in ("capture","replay")
plan=load(HERE/"protocollo.json",PLAN)
source=A/"misura.py"
lib={"__file__":str(source),"__name__":"photometry_v325"}
exec(compile(raw(source,plan["v325Code"]),str(source),"exec"),lib)
np,fits=lib["np"],lib["fits"]
from astropy.wcs import WCS
from astropy.io.votable import parse

old=load(A/"protocollo.json",plan["v325Plan"])
g=load(lib["G"]/"acquisizione.json",old["gInputsSha256"])
r=load(lib["R"]/"acquisizione-parziale.json",old["rInputsSha256"])["visits"]
pairs=load(lib["G"]/"riscontro.json",old["qualificationSha256"])["pairs"]
headers=load(HERE.parent/"BKL046-DECam-XP-g-r-v327/riscontro.json",plan["v327"])
meta={(row["field"],row["ccd"]):row["header"] for row in headers["pairs"]}
test={row["field"]:row for row in load(HERE.parent/"BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",plan["v392"])["fields"]}
earlier=load(HERE.parent/"BKL046-DECam-SkyMapper-tenuta-v399/riscontro.json",plan["v399"])
sky_prior=load(lib["GAIA"]/"riscontro.json",plan["gaiaV1"])
excluded={star["sourceId"] for field in sky_prior["fields"] for star in field["matches"] if star.get("strictSubset")}
assert all(set(row["calibrators"])<=excluded for row in earlier["fields"])
assert all(set(row["matches"])<=excluded for row in test.values())
excluded_sky={star["objectId"] for field in test.values() for star in field["matches"].values()}

COLUMNS=("object_id,raj2000,dej2000,gaia_dr3_id1,gaia_dr3_dist1,self_dist1,"
         "g_psf,e_g_psf,g_flags,g_nimaflags,g_ngood,r_psf,e_r_psf,r_flags,r_nimaflags,r_ngood,flags_psf,class_star")


def geometry(pair,band):
    base,tickets=(lib["G"],g) if band=="g" else (lib["R"],r)
    sci=tickets[pair[band]]["sci"]
    with fits.HDUList.fromstring(raw(base/sci["file"],sci["sha256"])) as image:
        detector=image[pair["ccd"]]
        ny,nx=detector.shape
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            wcs=WCS(detector.header).celestial
            edge_x=np.linspace(24,nx-25,17)
            edge_y=np.linspace(24,ny-25,17)
            x=np.r_[edge_x,edge_x,np.full(17,24),np.full(17,nx-25)]
            y=np.r_[np.full(17,24),np.full(17,ny-25),edge_y,edge_y]
            edge=wcs.all_pix2world(np.c_[x,y],0)
    assert np.isfinite(edge).all() and np.ptp(edge[:,0])<2
    return wcs,(ny,nx),dict(lo=edge.min(axis=0).tolist(),hi=edge.max(axis=0).tolist(),
                            warningTypes=sorted({w.category.__name__ for w in caught}))


def obtain(field,bounds):
    ra0,dec0=bounds["lo"]
    ra1,dec1=bounds["hi"]
    assert ra0<ra1 and dec0<dec1
    query=(f"SELECT TOP 160 {COLUMNS} FROM dr4.master WHERE "
           f"raj2000 BETWEEN {ra0:.8f} AND {ra1:.8f} AND dej2000 BETWEEN {dec0:.8f} AND {dec1:.8f} "
           "AND g_psf>15.8 AND g_psf<22 AND r_psf>15.8 AND r_psf<22 "
           "AND e_g_psf>0 AND e_g_psf<=0.05 AND e_r_psf>0 AND e_r_psf<=0.05 "
           "AND g_flags BETWEEN 0 AND 3 AND r_flags BETWEEN 0 AND 3 AND g_nimaflags=0 AND r_nimaflags=0 "
           "AND g_ngood>=2 AND r_ngood>=2 AND class_star>=0.9 AND gaia_dr3_id1>0 "
           "AND gaia_dr3_dist1 BETWEEN 0 AND 1 AND self_dist1>=8 ORDER BY g_psf,object_id")
    qfile=HERE/(field+".adql")
    rfile=HERE/(field+".vot")
    if mode=="capture":
        save(qfile,(query+"\n").encode())
        payload=urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="votable",MAXREC=200,QUERY=query)).encode()
        with urlopen(Request(plan["endpoint"],data=payload,headers={"User-Agent":"DigitalStarGate/BKL046"}),timeout=30) as reply:
            body=reply.read(2000001)
        assert len(body)<=2000000
        save(rfile,body)
    assert qfile.read_bytes()==(query+"\n").encode()
    body=rfile.read_bytes()
    result=parse(BytesIO(body))
    status={x.value for res in result.resources for x in res.infos if x.name=="QUERY_STATUS"}
    assert status=={"OK"},status
    table=result.get_first_table().to_table()
    assert set(table.colnames)==set(COLUMNS.split(",")) and len(table)<=160
    training={}
    count={}
    prior=set()
    for row in table:
        if any(np.ma.is_masked(row[k]) for k in table.colnames):
            count["invalid"]=count.get("invalid",0)+1
            continue
        sid=str(int(row["gaia_dr3_id1"]))
        oid=str(row["object_id"])
        if sid in excluded or oid in excluded_sky:
            prior.add(sid)
            continue
        if int(row["flags_psf"])&12:
            count["neighborFlag"]=count.get("neighborFlag",0)+1
            continue
        assert sid not in training and str(oid) not in {x["objectId"] for x in training.values()}
        training[sid]=dict(objectId=oid,ra=float(row["raj2000"]),dec=float(row["dej2000"]),
                            g=float(row["g_psf"]),r=float(row["r_psf"]))
    return training,dict(rows=len(table),excludedPrior=len(prior),rejects=count,
        querySha256=sha256(qfile.read_bytes()).hexdigest(),replySha256=sha256(body).hexdigest())


def measure(field):
    visits=[p for p in pairs if p["field"]==field]
    geom={(p["ccd"],band):geometry(p,band) for p in visits for band in "gr"}
    bounds={side:[select(item[2][side][axis] for item in geom.values()) for axis in (0,1)]
            for side,select in (("lo",max),("hi",min))}
    training,query=obtain(field,bounds)
    viable=set(training)
    trial={}
    for pair in visits:
        ccd=pair["ccd"]
        by_band={}
        with ExitStack() as stack:
            for band,base,tickets in (("g",lib["G"],g),("r",lib["R"],r)):
                frame=lib["image"](stack,base,tickets[pair[band]],ccd)
                wcs,(ny,nx),_=geom[ccd,band]
                ids=sorted(training)
                sky=[[training[sid]["ra"],training[sid]["dec"]] for sid in ids]
                got={}
                for sid,xy in zip(ids,wcs.all_world2pix(sky,0) if ids else (),strict=True):
                    x,y=xy
                    if not np.isfinite(xy).all() or not (24<=x<nx-24 and 24<=y<ny-24):
                        continue
                    values,_=lib["evaluate"](frame,xy,old)
                    sample=values.get("fixed-0",{})
                    if "instrumentalMag5" in sample:
                        value=sample["instrumentalMag5"]+meta[field,ccd][band]["MAGZERO"]-training[sid][band]
                        assert isfinite(value)
                        got[sid]=value
                by_band[band]=got
        sample=by_band["g"].keys() & by_band["r"].keys()
        viable.intersection_update(sample)
        trial[ccd]=by_band
    evidence={}
    for pair in visits:
        ccd=pair["ccd"]
        exp=str(meta[field,ccd]["g"]["EXPNUM"])
        holdout=test[field]["exposures"][exp]
        assert holdout["rExposure"]==meta[field,ccd]["r"]["EXPNUM"] and viable.isdisjoint(holdout["stars"])
        calibrated={sid:{band:trial[ccd][band][sid] for band in "gr"} for sid in sorted(viable)}
        entry=dict(train=len(calibrated),test=holdout["n"],calibrationSources=calibrated)
        if len(calibrated)<3:
            evidence[exp]={**entry,"status":"INSUFFICIENT_CALIBRATORS"}
            continue
        offsets={band:median(v[band] for v in calibrated.values()) for band in "gr"}
        results={}
        for band in ("g","r","pairedColor"):
            shift=offsets["g"]-offsets["r"] if band=="pairedColor" else offsets[band]
            before=[v[band] for v in holdout["stars"].values()]
            after=[v-shift for v in before]
            def metric(seq):
                return dict(median=median(seq),rms=sqrt(sum(v*v for v in seq)/len(seq)))
            results[band]=dict(raw=metric(before),adjusted=metric(after))
        evidence[exp]={**entry,"status":"DESCRIPTIVE","offsets":offsets,"metrics":results}
    return dict(field=field,bounds=bounds,query=query,catalogueCandidates=len(training),
                qualified={sid:training[sid] for sid in sorted(viable)},exposures=evidence)


with ThreadPoolExecutor(max_workers=2) as pool:
    rows=list(pool.map(measure,("NGC1291","NGC253")))
assert rows[0]["qualified"].keys().isdisjoint(rows[1]["qualified"])
result=dict(schema="BKL046_DECAM_WCS_EXTENDED_CALIBRATION_RESULT_V1",planSha256=PLAN,
            fields=rows,nativeStarted=False,scientificClosures=0)
save(Path(out),(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
for row in rows:
    print(row["field"],row["query"]["rows"],row["catalogueCandidates"],len(row["qualified"]),flush=True)