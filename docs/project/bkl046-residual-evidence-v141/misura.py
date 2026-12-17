"""Measure centroid transfer across separate observing epochs of the LMC calibration field."""
from collections import Counter
import csv
from hashlib import file_digest, sha256
from io import StringIO
import json
from pathlib import Path
import sys
import warnings

METHODS = ("peak3", "fixed5", "fixed7")


def read(path, digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest,path
    return raw


def helper(path, digest, name):
    scope={"__name__":"verified_helper"}
    exec(compile(read(path,digest),str(path),"exec"),scope)
    return scope[name]


def main(out, root, volume, deps, expected):
    sys.path.insert(0,str(deps))
    import astropy
    from astropy import units as u
    from astropy.coordinates import SkyCoord,get_body_barycentric
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import WCS,FITSFixedWarning
    import numpy as np
    assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
    warnings.filterwarnings("ignore",category=FITSFixedWarning)

    p=json.loads(read(out/"protocollo.json",expected))
    anchor_root=volume/p["anchorFolder"]
    original=json.loads(read(anchor_root/"acquisition.json",p["anchorManifest"]))
    ref,=[entry for entry in original["entries"] if entry["file"]==p["anchor"]+"_flc.fits"]
    assert ref["seconds"]==349
    manifest=json.loads(read(root/"acquisition.json",p["acquisition"]))
    frozen=json.loads(read(root/"acquisition-plan.json",manifest["planSha256"]))
    read(root/"catalogo.csv",frozen["catalogSha256"])
    captures=[(anchor_root/"source"/ref["file"],ref)]
    captures.extend((root/"source"/entry["file"],entry) for entry in manifest["entries"])
    assert len(captures)==6
    read(out/"query.adql",p["querySha256"])
    gaia_root=volume/"BKL046-WFC3-47Tuc-Gaia-centri-v1"

    fixed=helper(volume/"BKL046-WFC3-47Tuc-finestre-fisse-v1"/"misura.py",p["fixedCode"],"center")
    table=list(csv.DictReader(StringIO(read(out/"gaia-covarianza.csv",p["catalog"]).decode("utf-8-sig"))))
    ids=[r["source_id"] for r in table]
    assert len(set(ids))==len(ids)==p["catalogRows"]

    def values(key, missing=0.):
        return np.array([float(r[key]) if r[key] else missing for r in table])

    roles=["holdout" if sha256(s.encode()).digest()[0]%2 else "training" for s in ids]
    clean=np.isfinite(values("ruwe",np.nan)) & (values("ruwe",np.nan)<=1.4)
    for key in ("pmra","pmdec","ra_error","dec_error"):
        clean &= np.isfinite(values(key,np.nan))
    peak_plan=dict(peakSearchPx=4,maximumSaturationElectrons=45000,minimumPatchSNR=20)
    fixed_plan=dict(minSkyPixels=45,minSNR=20,maxPeak=45000)
    cone=SkyCoord(*p["referenceCone"][:2],unit="deg")
    measured={}
    masks={}
    exposures=[]
    for path,receipt in captures:
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==receipt["sha256"]
        assert path.stat().st_size==receipt["bytes"]
        with fits.open(path,memmap=False) as file:
            header=file[0].header
            name=header["ROOTNAME"].lower()
            assert receipt["file"]==name+"_flc.fits"
            assert [header["TARGNAME"],header["PROPOSID"],header["EXPTIME"]]==p["observations"][name]
            assert header["FILTER"]=="F606W" and header["EXPFLAG"]=="NORMAL" and header["SCAN_TYP"]=="N"
            exposures.append(dict(observation=name,mjd=header["EXPSTART"],roll=header["PA_V3"]))
            epoch=Time((header["EXPSTART"]+header["EXPEND"])/2,format="mjd",scale="utc")
            dt=epoch.tcb.jyear-values("ref_epoch")
            lon=np.deg2rad(values("ra")+dt*values("pmra")/3.6e6/np.cos(np.deg2rad(values("dec"))))
            lat=np.deg2rad(values("dec")+dt*values("pmdec")/3.6e6)
            vect=np.array([np.cos(lat)*np.cos(lon),np.cos(lat)*np.sin(lon),np.sin(lat)])
            earth=get_body_barycentric("earth",epoch).xyz.to_value("au")
            vect-=earth[:,None]*np.deg2rad(np.maximum(0.,values("parallax"))/3.6e6)
            position=SkyCoord(x=vect[0]*u.one,y=vect[1]*u.one,z=vect[2]*u.one,
                              representation_type="cartesian",frame="icrs").spherical
            distance=vect/np.linalg.norm(vect,axis=0)
            dec=position.lat.deg
            order=np.argsort(dec,kind="stable")
            sorted_dec=dec[order]
            half=1.2/3600
            isolated=np.ones(len(ids),dtype=bool)
            for idx, dec0 in enumerate(dec):
                first,last=np.searchsorted(sorted_dec,[dec0-half,dec0+half])
                nears=order[first:last]
                nears=nears[nears!=idx]
                if len(nears):
                    chord=np.linalg.norm(distance[:,nears]-distance[:,idx,None],axis=0)
                    isolated[idx]=not (chord<2*np.sin(np.deg2rad(half)/2)).any()
            for sci in (h for h in file if h.name=="SCI"):
                chip=int(sci.header["CCDCHIP"])
                assert sci.header["BUNIT"]=="ELECTRONS"
                wcs=WCS(sci.header,file).celestial
                height,width=sci.shape
                edge=np.linspace(0,1,50)
                xs=np.concatenate([edge,edge,edge*0,edge*0+1])*(width-1)
                ys=np.concatenate([edge*0,edge*0+1,edge,edge])*(height-1)
                footprint=float(cone.separation(wcs.pixel_to_world(xs,ys)).deg.max())
                assert footprint+.001 < p["referenceCone"][2],(name,chip,footprint)
                candidates=np.array(wcs.world_to_pixel_values(position.lon.deg,position.lat.deg)).T
                inside=(candidates[:,0]>=0)&(candidates[:,0]<width)&(candidates[:,1]>=0)&(candidates[:,1]<height)
                sci_data,err,dq=sci.data,file["ERR",sci.ver].data,file["DQ",sci.ver].data
                if name==p["anchor"]:
                    measured[name,chip]=[]
                else:
                    masks[name,chip]=[]
                for idx in np.where(inside)[0]:
                    xy=candidates[idx]
                    if not clean[idx] or not isolated[idx]:
                        continue
                    if roles[idx]!="holdout":
                        continue
                    x,y=np.rint(xy).astype(int)
                    if not (6<=x<width-6 and 6<=y<height-6):
                        continue
                    cut=np.s_[y-6:y+7,x-6:x+7]
                    core=np.s_[y-3:y+4,x-3:x+4]
                    if name==p["anchor"]:
                        verdict,truth=fixed(np,sci_data,err,dq,xy,3,fixed_plan)
                        if verdict!="MEASURED":
                            continue
                        image=sci_data[cut].astype(float)
                        errors=err[cut].astype(float)
                        dq13=dq[cut]
                        measured[name,chip].append(dict(id=ids[idx],origin=[int(x),int(y)],
                                                         image=image,err=errors,dq=dq13.copy(),truth=truth))
                    else:
                        flags=dq[core]
                        selected=(flags&p["hotBit"])!=0
                        any_other=(flags&~p["hotBit"])!=0
                        count=int(selected.sum())
                        if 1<=count<=p["maxHotPixels"] and not any_other.any():
                            assert np.isfinite(err[core]).all() and (err[core]>0).all()
                            masks[name,chip].append((ids[idx],selected.copy()))
    assert len(measured)==2 and len(masks)==10 and all(masks.values())
    offsets=np.arange(-6,7)
    radial=np.maximum(abs(offsets[:,None]),abs(offsets[None,:]))
    row7=np.arange(-3,4)
    cy,cx=np.meshgrid(row7,row7,indexing="ij")
    inner=np.maximum(abs(cx),abs(cy))<=1

    def fit_star(star,mask,mode):
        if mode=="symmetric":
            mask=mask|mask[::-1,::-1]
        keep=~mask
        if keep.sum()<p["minPixels"] or not keep[inner].all():
            return "INSUFFICIENT_CLEAN_GEOMETRY",None
        image,err,dq=(star[key] for key in ("image","err","dq"))
        good=(dq==0)&np.isfinite(image)&np.isfinite(err)&(err>0)
        sky=good&(radial>=5)
        assert sky.sum()>=45 and good[3:10,3:10].all()
        values=image[3:10,3:10][keep]
        noise=err[3:10,3:10][keep]
        net=values-np.median(image[sky])
        if net.sum()/np.linalg.norm(noise)<p["minSNR"]:
            return "LOW_SNR",None
        pos=np.maximum(net,0)
        dx,dy=[float(np.dot(grid[keep],pos)/pos.sum()) for grid in (cx,cy)]
        center=np.array(star["origin"])+[dx,dy]
        return "MEASURED",float(np.linalg.norm(center-star["truth"]))

    groups=[]
    for (_,chip),stars in sorted(measured.items()):
        stars=sorted(stars,key=lambda star:star["id"])
        for star in stars:
            status,err=fit_star(star,np.zeros((7,7),dtype=bool),"direct")
            assert status=="MEASURED" and err<1e-10
        for exposure in p["targets"]:
            pool=sorted(masks[exposure,chip],key=lambda x:x[0])
            rows=[]
            for star in stars:
                sid=star["id"]
                bucket=int.from_bytes(sha256((sid+"|"+exposure).encode()).digest()[:8],"big")%len(pool)
                donor,mask=pool[bucket]
                assert sum(mask.ravel())>=1
                item=dict(sourceId=sid,donorId=donor,hotPixels=int(mask.sum()),
                          phases=[float(x-y) for x,y in zip(star["truth"],star["origin"],strict=True)])
                for mode in ("direct","symmetric"):
                    status,error=fit_star(star,mask,mode)
                    item[mode]=dict(status=status,errorPx=error)
                rows.append(item)
            summary={}
            for mode in ("direct","symmetric"):
                scores=[r[mode]["errorPx"] for r in rows if r[mode]["status"]=="MEASURED"]
                assert scores
                summary[mode]=dict(measured=len(scores),p90=float(np.quantile(scores,.9)),
                                   tail01=sum(v>.1 for v in scores),tail025=sum(v>.25 for v in scores))
            comparable=[r for r in rows if r["direct"]["status"]==r["symmetric"]["status"]=="MEASURED"]
            paired={mode:dict(n=len(comparable),p90=float(np.quantile([r[mode]["errorPx"] for r in comparable],.9)),
                              tail01=sum(r[mode]["errorPx"]>.1 for r in comparable)) for mode in ("direct","symmetric")}
            groups.append(dict(exposure=exposure,chip=chip,cleanStars=len(stars),maskPool=len(pool),summary=summary,
                               matchedSupport=paired,rows=rows))
    assert len(groups)==10
    report=dict(schema=p["schema"],protocolSha256=expected,groups=groups,
                observedDqMasksSyntheticPlacement=True,actualLateCentroidsValidated=False,
                absoluteTruth=False,nativeExecutions=0,scientificClosures=0)
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    with (out/"riepilogo.json").open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())


if __name__=="__main__":
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
