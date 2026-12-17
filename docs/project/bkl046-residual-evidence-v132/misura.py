"""Propagate Gaia DR3 formal covariance into pinned WFC3 coordinates."""
import csv
from hashlib import file_digest,sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import sys
import warnings


def read(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin,path
    return raw


def main(output,source,paired,volume,deps,plan_pin):
    sys.path.insert(0,str(deps))
    import astropy
    from astropy.coordinates import get_body_barycentric
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    plan=json.loads(read(output/"protocollo.json",plan_pin))
    read(output/"query.adql",plan["querySha256"])
    stock=json.loads(read(source/"riepilogo.json",plan["centers"]))
    old=json.loads(read(paired/"riepilogo.json",plan["paired"]))
    baseline=json.loads(read(source/"protocollo.json",stock["protocolSha256"]))

    def catalog(path,digest):
        stream=StringIO(read(path,digest).decode("utf-8-sig"))
        rows=list(csv.DictReader(stream))
        indexed={r["source_id"]:r for r in rows}
        assert len(rows)==len(indexed)==9845
        return indexed

    reference=catalog(source/"gaia-dr3.csv",plan["originalCatalog"])
    supplement=catalog(output/"gaia-covarianza.csv",plan["catalog"])
    assert reference.keys()==supplement.keys()
    assert all(row.items()<=supplement[identity].items() for identity,row in reference.items())
    names=plan["parameters"]
    assert names==["ra","dec","parallax","pmra","pmdec"]
    ia=list(combinations(range(5),2))
    used=sorted({row["sourceId"] for cell in stock["fields"] for row in cell["rows"] if "heldout" in row})

    def matrix(identity):
        g=supplement[identity]
        sig=np.array([float(g[k+"_error"]) for k in names])
        assert np.isfinite(sig).all() and (sig>0).all()
        corr=np.eye(5)
        for i,j in ia:
            value=float(g[f"{names[i]}_{names[j]}_corr"])
            assert np.isfinite(value) and abs(value)<=1
            corr[i,j]=corr[j,i]=value
        result=corr*sig[:,None]*sig[None,:]
        assert np.linalg.eigvalsh(result).min()>0
        return result

    cov={identity:matrix(identity) for identity in used}
    short,long=baseline["observations"]
    calibrations={}
    epochs={}
    for label,manifest in baseline["acquisitions"].items():
        listing=json.loads(read(volume/label/"acquisizione.json",manifest))["records"]
        for row in listing:
            name=row["observation"]
            if name not in (short,long):
                continue
            item,=row["entries"]
            path=volume/label/"source"/item["file"]
            with path.open("rb") as file:
                assert file_digest(file,"sha256").hexdigest()==item["sha256"]
            with fits.open(path,memmap=True) as file:
                h=file[0].header
                assert (h["ROOTNAME"].lower(),h["PROPOSID"],h["TARGNAME"],h["FILTER"])==(name,11452,"47TUC","F606W")
                epochs[name]=Time((h["EXPSTART"]+h["EXPEND"])/2,format="mjd",scale="utc")
                for ext in (ext for ext in file if ext.name=="SCI"):
                    calibrations[(name,ext.header["CCDCHIP"])]=WCS(ext.header,file).celestial
    assert len(calibrations)==4
    gps={k:(time.tcb.jyear,get_body_barycentric("earth",time).xyz.to_value("au")) for k,time in epochs.items()}

    def sky_position(g,obs,delta,clip=False):
        t,earth=gps[obs]
        ra,dec,parallax,ma,md=(float(g[k]) for k in names)
        cos_ref=np.cos(np.deg2rad(dec))
        ra+=delta[0]/3.6e6/cos_ref
        dec+=delta[1]/3.6e6
        if clip:
            parallax=max(0.,parallax)
        parallax+=delta[2]
        dt=t-float(g["ref_epoch"])
        ra+=dt*(ma+delta[3])/3.6e6/np.cos(np.deg2rad(dec))
        dec+=dt*(md+delta[4])/3.6e6
        lon,lat=np.deg2rad([ra,dec])
        sky=np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
        sky-=earth*np.deg2rad(parallax/3.6e6)
        longitude=np.rad2deg(np.arctan2(sky[1],sky[0]))%360
        latitude=np.rad2deg(np.arctan2(sky[2],np.hypot(*sky[:2])))
        return np.array([longitude,latitude])

    def pixels(wcs, angular):
        return wcs.all_world2pix([angular],0,tolerance=1e-10,maxiter=50)[0]

    def derivatives(g,obs):
        values=[]
        for epsilon in plan["steps"]:
            columns=[(sky_position(g,obs,d)-sky_position(g,obs,-d))/(2*epsilon)
                     for d in np.eye(5)*epsilon]
            values.append(np.array(columns).T)
        assert np.max(abs(values[0]-values[1]))<1e-11
        return values[0]

    def local_map(wcs, angular):
        columns=[]
        for epsilon in plan["steps"]:
            columns.append(np.array([(pixels(wcs,angular+d)-pixels(wcs,angular-d))/(2*epsilon)
                            for d in np.eye(2)*epsilon/3.6e6]).T)
        assert np.max(abs(columns[0]-columns[1]))<3e-5
        return columns[0]*3.6e6

    def metrics(values):
        return dict(median=float(np.median(values)),p90=float(np.quantile(values,.9)),max=float(max(values)))

    def error(J,c):
        cxy=J@c@J.T
        eig=np.linalg.eigvalsh(cxy)
        assert np.isfinite(eig).all() and eig[0]>0
        return cxy,float(np.sqrt(np.trace(cxy))),float(np.sqrt(eig[1]))

    fields=[]
    for cell in stock["fields"]:
        name,chip=cell["observation"],cell["chip"]
        wcs=calibrations[name,chip]
        rows=[]
        for row in (r for r in cell["rows"] if "heldout" in r):
            identity=row["sourceId"]
            g=supplement[identity]
            delta=np.array(row["center"])-row["projection"]
            assert np.max(abs(pixels(wcs,sky_position(g,name,np.zeros(5),clip=True))-row["projection"]))<1e-5
            cxy,sigma,major=error(local_map(wcs,sky_position(g,name,np.zeros(5)))@derivatives(g,name),cov[identity])
            q=float(np.sqrt(delta@np.linalg.solve(cxy,delta)))
            rows.append(dict(sourceId=identity,gaiaFormalRmsPx=sigma,gaiaFormalMajorPx=major,
                             rawResidualPx=float(np.linalg.norm(delta)),gaiaOnlyMahalanobis=q,
                             negativeParallax=float(g["parallax"])<0,gaiaCovariancePixel=cxy.tolist()))
        assert len(rows)==cell["result"]["holdout"]
        fields.append(dict(observation=name,chip=chip,count=len(rows),rows=rows,
                           summary={k:metrics([r[k] for r in rows]) for k in
                                    ("gaiaFormalRmsPx","gaiaFormalMajorPx","rawResidualPx","gaiaOnlyMahalanobis")},
                           beyondGaiaOnly3Sigma=sum(r["gaiaOnlyMahalanobis"]>3 for r in rows)))

    common=[]
    for cell in old["byChip"]:
        chip=cell["chip"]
        frame=calibrations[short,chip]
        records=[]
        for row in cell["rows"]:
            identity=row["sourceId"]
            g=supplement[identity]
            ja,jb=(derivatives(g,name) for name in (short,long))
            diff=local_map(frame,sky_position(g,short,np.zeros(5)))@(jb-ja)
            _,sigma,_=error(diff,cov[identity])
            records.append(dict(sourceId=identity,gaiaDifferentialFormalRmsPx=sigma,
                                measuredDifferentialPx=float(np.linalg.norm(row["differentialXY"]))))
        common.append(dict(chip=chip,pairs=len(records),rows=records,
                           summary={key:metrics([r[key] for r in records]) for key in
                                    ("gaiaDifferentialFormalRmsPx","measuredDifferentialPx")}))
    assert sum(x["count"] for x in fields)==1048 and sum(x["pairs"] for x in common)==424
    report=dict(schema=plan["schema"],protocolSha256=plan_pin,fields=fields,paired=common,
                uniqueSources=len(used),formalGaiaTermOnly=True,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (output/"riepilogo.json").open("xb") as f:
        f.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:6]),sys.argv[6])
