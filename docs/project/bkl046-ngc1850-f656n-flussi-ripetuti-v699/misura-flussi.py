"""Measure stellar flux repeatability with detector-plane compensated apertures."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

FITS={
    "2010":("BKL046-SPCC-WFC3-conteggi-v667/ibch01ttq_flt.fits",
            "b11dcfba1b3908f5a2a34fc205cc4538e88661d175bd36c1c906b62eae95392f"),
    "2015-a":("BKL046-SPCC-NGC1850-ripetizioni-v672/icza01b0q-flc.fits",
              "78a7fbd2fe5ba5a66fc9ce11b318fab947f7b1eb6ccefe1fc3189b0250895451"),
    "2015-b":("BKL046-SPCC-NGC1850-ripetizioni-v672/icza01b7q-flc.fits",
              "9bed3e0d14dd593cd1ecbdecff1004d91d8011bb7edf12e1f6d8ee5b3e1c4606"),
    "2015-c":("BKL046-SPCC-NGC1850-ripetizioni-v672/icza01bbq-flc.fits",
              "366111206bad8e70c42c4bbf0ebe48e9e57e109f567946b8f3775a6b9cc11a80"),
}
GAIA="83d15dbde6f4db54b5a32072503022eac270dd9856606e9d0ac4b4e2ea6cc3a8"


def checked(path,pin):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def catalogue(path):
    ids=[]
    data=[]
    for line in checked(path,GAIA).read_text(encoding="utf-8").splitlines():
        terms=line.split("\t")
        sid=terms[0].strip()
        if not sid.isdecimal():
            continue
        def number(v):
            return float(v) if v.strip() else np.nan
        ids.append(sid)
        data.append([number(x) for x in terms[1:7]])
    tracks=np.array(data)
    valid=np.isfinite(tracks).all(axis=1)&(tracks[:,4]>=14)&(tracks[:,4]<=20)&(tracks[:,5]<=1.4)
    projected=(tracks[:,:2]-[77.17,-68.76])*[3600*np.cos(np.deg2rad(-68.76)),3600]
    selected=[]
    for idx in np.flatnonzero(valid):
        sep=np.linalg.norm(projected-projected[idx],axis=1)
        brighter=tracks[:,4]<=tracks[idx,4]+2.5
        if not ((sep>0)&(sep<.7)&brighter).any():
            selected.append(idx)
    return [ids[i] for i in selected],tracks[selected]


def photometry(science,err,dq,xy,exptime,radius):
    x,y=xy
    if not (12<x<science.shape[1]-13 and 12<y<science.shape[0]-13):
        return None
    x0,y0=int(round(x))-11,int(round(y))-11
    sl=np.s_[y0:y0+23,x0:x0+23]
    data,sigma,flag=science[sl],err[sl],dq[sl]
    j,i=np.mgrid[:23,:23]
    good=np.isfinite(data)&np.isfinite(sigma)&(sigma>0)&(flag==0)
    core_search=np.hypot(i-(x-x0),j-(y-y0))<=1.85
    if not good[core_search].all():
        return None
    cy,cx=np.unravel_index(np.argmax(np.where(core_search,data,-np.inf)),data.shape)
    around=(abs(i-cx)<=1)&(abs(j-cy)<=1)
    if not good[around].all():
        return None
    sample=data[around].astype(float)
    weight=np.maximum(sample-np.min(sample),0)
    if weight.sum()<=0:
        return None
    xc=float(np.dot(i[around],weight)/weight.sum())
    yc=float(np.dot(j[around],weight)/weight.sum())
    if np.hypot(xc-(x-x0),yc-(y-y0))>1.85:
        return None
    rr=np.hypot(i-xc,j-yc)
    core=rr<=radius
    ring=(rr>=7)&(rr<=10)
    sky=ring&good
    if not good[core].all() or sky.sum()<.8*ring.sum():
        return None
    Xs=np.column_stack([np.ones(sky.sum()),i[sky]-xc,j[sky]-yc])
    Xc=np.column_stack([np.ones(core.sum()),i[core]-xc,j[core]-yc])
    sv=sigma[sky].astype(float)**2
    normal=Xs.T@(Xs/sv[:,None])
    v=Xc.sum(axis=0)
    coeff=np.linalg.solve(normal,v)@Xs.T/sv
    source=float(data[core].astype(float).sum()-coeff@data[sky])
    var=float(np.sum(sigma[core].astype(float)**2)+np.dot(coeff**2,sv))
    marked=bool(np.all(flag[core]==0))
    if not marked or source <= 0 or source/np.sqrt(var)<12:
        return None
    return dict(rate=source/exptime,variance=var/exptime**2,xy=[xc+x0,yc+y0])


def load(root,label,ids,stars,pam):
    name,pin=FITS[label]
    with fits.open(checked(root/name,pin),memmap=False) as image:
        head=image[0].header
        sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2]
        if head["FILTER"]!="F656N" or sci.header["BUNIT"].strip().upper()!="ELECTRONS":
            raise ValueError("Unexpected filter or flux units")
        epoch=Time((head["EXPSTART"]+head["EXPEND"])/2,format="mjd",scale="utc").jyear
        ra,dec,pma,pmd,_,_=stars.T
        positions=np.column_stack((ra+pma*(epoch-2016)/(3_600_000*np.cos(np.deg2rad(dec))),
                                   dec+pmd*(epoch-2016)/3_600_000))
        wcs=WCS(sci.header,fobj=image)
        xy=wcs.all_world2pix(positions,0,quiet=True)
        h=sci.header
        x,y=-h["LTV1"],-h["LTV2"]
        if min(x,y)<0 or not float(x).is_integer() or not float(y).is_integer() or h["LTM1_1"]!=1 or h["LTM2_2"]!=1:
            raise ValueError("Invalid PAM offsets or detector sampling")
        x,y=int(x),int(y)
        height,width=sci.data.shape
        area=pam[y:y+height,x:x+width]
        if area.shape!=sci.data.shape or not np.all(np.isfinite(area)&(area>0)):
            raise ValueError("Bad PAM slice")
        science,err=sci.data*area,image["ERR",sci.ver].data*area
        dq=image["DQ",sci.ver].data
        exptime=head["EXPTIME"]
        out={}
        for sid,seed in zip(ids,xy,strict=True):
            for radius in (3,5):
                m=photometry(science,err,dq,seed,exptime,radius)
                if m is not None:
                    out.setdefault(sid,{})[radius]=m
    return dict(date=head["DATE-OBS"],mjd=head["EXPSTART"],
                exposureSeconds=exptime,root=head["ROOTNAME"]),out


def compare(first,last,reference,radius):
    a=first[1]
    b=last[1]
    region=reference[1]
    calibration=[]
    test=[]
    controls=[]
    for sid in sorted(a.keys()&b.keys()&region.keys()):
        if not all(radius in x[sid] for x in (a,b,region)):
            continue
        x,y=region[sid][radius]["xy"]
        block=(int(x)//96,int(y)//96)
        z=(73856093*block[0])^(19349663*block[1])
        u,v=a[sid][radius],b[sid][radius]
        l=float(np.log(u["rate"]/v["rate"]))
        e=float(np.sqrt(u["variance"]/u["rate"]**2+v["variance"]/v["rate"]**2))
        row=(sid,block,l,e)
        if z%3==0:
            controls.append(row)
        elif z%3==1:
            calibration.append(row)
        else:
            test.append(row)
    if min(map(len,(controls,calibration,test)))<20:
        return dict(status="INSUFFICIENT_SAMPLE",controls=len(controls),calibration=len(calibration),test=len(test))
    shift=float(np.median([r[2] for r in controls]))
    scale=sorted(abs(r[2]-shift)/r[3] for r in calibration)
    index=int(np.ceil(.95*(len(scale)+1)))-1
    if index>=len(scale):
        raise ValueError("Insufficient calibration")
    cutoff=scale[index]
    z=np.array([(r[2]-shift)/r[3] for r in test])
    scores={}
    for label,q in (("diagonal",1.96),("calibrated",cutoff)):
        scores[label]=dict(count=int(np.count_nonzero(abs(z)<=q)),fraction=float(np.mean(abs(z)<=q)))
    return dict(status="MEASURED",controls=len(controls),calibration=len(calibration),test=len(test),logZeroPoint=shift,
                calibrationMultiplier=cutoff,testScores=scores,
                regions={label:len({r[1] for r in group}) for label,group in
                    (("controls",controls),("calibration",calibration),("test",test))},
                testRows=[dict(sourceId=r[0],block=r[1],standardized=float(v))
                          for r,v in zip(test,z,strict=True)])


def main(root):
    path=root/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv"
    ids,stars=catalogue(path)
    pam_file=root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits"
    pam_pin="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"
    pam=fits.getdata(checked(pam_file,pam_pin))
    measured={name:load(root,name,ids,stars,pam) for name in FITS}
    ref=measured["2015-c"]
    comparisons={label:{r:compare(measured[label],ref,ref,r) for r in (3,5)}
                 for label in ("2015-a","2015-b","2010")}
    transfer={}
    for radius in (3,5):
        a,b=[comparisons[k][radius] for k in ("2015-a","2015-b")]
        if not (a["status"]==b["status"]=="MEASURED"):
            continue
        def coverage(other,target):
            q=other["calibrationMultiplier"]
            x=np.abs([r["standardized"] for r in target["testRows"]])
            return dict(multiplier=q,test=len(x),covered=int(np.count_nonzero(x<=q)),
                        intervalScore=float(np.mean(2*q+40*np.maximum(x-q,0))))
        transfer[radius]={"a_to_b":coverage(a,b),"b_to_a":coverage(b,a)}
    print(json.dumps(dict(schema="BKL046-F656N-stellar-repeatability-v699",sourceCount=len(ids),
                          images={k:v[0] for k,v in measured.items()},pins=FITS,
                          pamSha256=pam_pin,comparisons=comparisons,transfer=transfer,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
