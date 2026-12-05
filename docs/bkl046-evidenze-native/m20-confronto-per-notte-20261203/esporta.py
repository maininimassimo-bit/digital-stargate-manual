from collections import defaultdict
from hashlib import file_digest,sha256
from io import BytesIO
import itertools
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile


STEMS={
    1292120:("campi-estesi-v1-input/M20-science.fits","campi-estesi-v1-input/M20-dq.fits",
             "f24eec37a1c8a87a00bab204028e88d3bcfd164dedf32b45a6153a03a31f255a","62e85bd7b03c5277898c3a44e8e6535ca481b65bd9f6d7d1817cea9ffbbf121f"),
    1292121:("dither-v1-input/M20-science.fits","dither-v1-input/M20-dq.fits",
             "91cded204942a005999fb9ec8c59ba89de64991a0a03b49ed45aa731bd856c37","d7f1fa1c4c349d95ca1bcefa604b45acfd737226b61dc80b7759a7b3f48fbe4d"),
    1290036:("supporto-SCI-v1-input/M20-3-sci.fits","supporto-comune-v1-input/M20-3-dq.fits",
             "9314747160d46b28b7eb44226a4e80281c4b941dabe2f8b945876242d39b4ebe","26ae3467f1187a5a4afbd62b89e8b1e6b289bd24d460a1f4f0d1ae0736681c89"),
    1290037:("supporto-SCI-v1-input/M20-4-sci.fits","supporto-comune-v1-input/M20-4-dq.fits",
             "3ef6ee9992218958ec5e7e01bbfc9b9d1f8eaf60e2740a75239887ccbd35e060","dbe61c8340d92627d64287f4e1e886e9f44621b0aea873b6028e2b89a6da93f8"),
}


def check(path,pin):
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=pin:
            raise ValueError(f"Different content at {path}")
    return path


def section(text):
    m=re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]",text)
    if not m:
        raise ValueError(f"Invalid DET section {text}")
    x0,x1,y0,y1=map(int,m.groups())
    if not (x0<=x1 and y0<=y1):
        raise ValueError("Reversed sections need an independent orientation check")
    return slice(y0-1,y1),slice(x0-1,x1)


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.io.votable import parse_single_table
    from astropy.time import Time
    from astropy.wcs import WCS

    capture_sha="672cc7e66b8fc0c91dda14584c06e74bc679241658f42df50defba362b8cc1b8"
    raw_dir=archive/"BKL046-MARS-M20-DECam-raw-instcal-20261203"
    capture=json.loads(check(raw_dir/"acquisizione.json",capture_sha).read_bytes())
    gaia=check(archive/"BKL046-MARS-DECam-maschera-Gaia-v1.zip",
               "2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819")
    with ZipFile(gaia) as z:
        entry,=json.loads(z.read("cataloghi.json"))["fields"]["M20"]["parts"]
        raw=z.read(entry["name"]+".vot")
        if sha256(raw).hexdigest()!=entry["sha256"]:
            raise ValueError("Different Gaia rows")
        table=parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
        helper=z.read("analisi.py").decode("utf-8-sig")
    method,found,_=helper.partition("\ndef main():")
    if not found:
        raise ValueError("Gaia propagation boundary missing")
    ns={"__name__":"archived_gaia","__file__":str(directory/"confronta.py")}
    exec(compile(method,"Gaia-pinned-helper","exec"),ns)

    def geometry(region):
        outer=region=="outer"
        size=63 if outer else 21
        x,y=[v.ravel() for v in np.meshgrid(np.arange(size),np.arange(size))]

        w=WCS(naxis=2)
        w.wcs.crval=(270.2856210503295,-23.206966123595173) if outer else (270.53042606668174,-22.98215669016691)
        w.wcs.crpix=[1,1]
        w.wcs.cdelt=[1,1]
        w.wcs.ctype=["RA---TAN","DEC--TAN"]
        return w.pixel_to_world((x-size//2)*(.6/257),(y-size//2)*(.6/257)).icrs,x,y

    def lap(tile):
        c=tile[1:-1,1:-1]
        return 4*c-tile[:-2,1:-1]-tile[2:,1:-1]-tile[1:-1,:-2]-tile[1:-1,2:]

    def normalized(tile):
        data=lap(tile).ravel()
        center=np.median(data)
        limit=np.quantile(np.abs(data-center),.99)
        out=np.clip(data-center,-limit,limit)
        return out/np.linalg.norm(out)

    def align(raw,inst):
        ny,nx=inst.shape
        my,mx=raw.shape[0]-ny,raw.shape[1]-nx
        if not (0<=mx<=8 and 0<=my<=8):
            raise ValueError("Unexpected active-area difference")
        support=[(y,x) for x in (144,384,688,896,1120,1264,1536,1856) for y in (320,1024,1760,2400,3100,3650)]
        truth=[normalized(inst[y:y+96,x:x+96]) for y,x in support]
        scored=[[] for _ in truth]
        for fy,fx in itertools.product((False,True),repeat=2):
            oriented=raw[::(-1 if fy else 1),::(-1 if fx else 1)]
            for dy,dx in itertools.product(range(my+1),range(mx+1)):
                for rank,(truth_patch,(y,x)) in enumerate(zip(truth,support,strict=True)):
                    slice_=oriented[y+dy:y+dy+96,x+dx:x+dx+96]
                    scored[rank].append((float(truth_patch@normalized(slice_)),dx,dy,fx,fy))
        top=[sorted(v,reverse=True)[:2] for v in scored]
        accepted=[i for i,r in enumerate(top) if r[0][0]>=.15 and r[0][0]-r[1][0]>=.04]
        locations={top[i][0][1:] for i in accepted}
        if len(locations)!=1 or len({support[i][1]<nx//2 for i in accepted})!=2:
            raise ValueError(f"Detector registration ambiguous {top}")
        dx,dy,fx,fy=locations.pop()
        if fx or fy:
            raise ValueError("Unexpected detector flip")
        return dx,dy,[dict(y=y,x=x,accepted=i in accepted,topTwo=top[i]) for i,(y,x) in enumerate(support)]

    def active(raw):
        header=raw.header
        data=np.asarray(raw.data)
        footprint=section(header["DATASEC"])
        y0,x0=footprint[0].start,footprint[1].start
        ny,nx=data[footprint].shape
        scalar=np.full((ny,nx),np.nan)
        rows=scalar.copy()
        ok=np.zeros((ny,nx),dtype=bool)
        amps=np.full((ny,nx),-1,dtype=np.int8)
        reports={}
        for flag,amplifier in enumerate(("A","B")):
            sy,sx=section(header["DATASEC"+amplifier])
            by,bx=section(header["BIASSEC"+amplifier])
            if (sy.start,sy.stop)!=(by.start,by.stop):
                raise ValueError("Overscan rows differ")
            signal=data[sy,sx].astype(float)
            bias=data[by,slice(bx.start+5,bx.stop-5)].astype(float)
            gain=float(header["GAIN"+amplifier])
            bias_rows=np.median(bias,axis=1)
            yy,xx=slice(sy.start-y0,sy.stop-y0),slice(sx.start-x0,sx.stop-x0)
            scalar[yy,xx]=(signal-np.median(bias))*gain
            rows[yy,xx]=(signal-bias_rows[:,None])*gain
            limit=float(header["SATURAT"+amplifier])
            ok[yy,xx]=np.isfinite(signal)&(signal<limit)
            amps[yy,xx]=flag
            reports[amplifier]=dict(gain=gain,overscanMedian=float(np.median(bias)),
                 rowMediansMinMax=[float(bias_rows.min()),float(bias_rows.max())],rawSaturationLimit=limit)
        if not (np.isfinite(rows).all() and (amps>=0).all()):
            raise ValueError("Incomplete active area")
        return scalar,rows,ok,amps,reports

    def sample(data,raw_valid,amps,inst,dq,sky):
        w=WCS(inst.header).celestial
        u,v=w.world_to_pixel(sky)
        valid=np.isfinite(u)&np.isfinite(v)&(u>=0)&(v>=0)&(u<inst.shape[1]-1)&(v<inst.shape[0]-1)
        ids=np.flatnonzero(valid)
        x,y=np.floor(u[ids]).astype(int),np.floor(v[ids]).astype(int)
        fx,fy=u[ids]-x,v[ids]-y
        sameamp=amps[y,x]
        take=np.ones(len(ids),dtype=bool)
        result=np.zeros((len(data),len(ids)))
        for dx,dy,weight in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),
                             (0,1,(1-fx)*fy),(1,1,fx*fy)):
            xx,yy=x+dx,y+dy
            good=raw_valid[yy,xx]&(dq[yy,xx]==0)&(amps[yy,xx]==sameamp)
            vals=np.array([p[yy,xx] for p in data])
            good &= np.isfinite(vals).all(axis=0)
            take &= good
            result+=np.where(good,vals,0)*weight
        values=np.full((len(data),len(sky)),np.nan)
        values[:,ids[take]]=result[:,take]
        amp=np.full(len(sky),-1)
        amp[ids[take]]=sameamp[take]
        return values,amp

    regions={name:dict(geo=geometry(name),ccd=ccd,detectorNum=num,series={})
             for name,ccd,num in (("center","N5",36),("outer","N11",42))}
    validated=[]
    identity=("EXPNUM","OBSID","DATE-OBS","FILTER","EXPTIME")
    for record in capture["assets"]:
        exp=record["exposure"]
        si,dq,si_sha,dq_sha=STEMS[exp]
        sources=[check(archive/("BKL046-MARS-DECam-"+p),digest)
                 for p,digest in ((si,si_sha),(dq,dq_sha))]
        raw_path=check(raw_dir/record["file"],record["sha256"])
        with fits.open(raw_path,memmap=False) as raw, fits.open(sources[0],memmap=False) as inst, \
             fits.open(sources[1],memmap=False) as quality:
            ids={k:raw[0].header[k] for k in identity}
            if ids["EXPNUM"]!=exp or any(inst[0].header[k]!=val or quality[0].header[k]!=val
                                       for k,val in ids.items()):
                raise ValueError("Different exposure identity")
            info=dict(exposure=exp,identity=ids,skySubKeyword=inst[0].header.get("SKYSUB"),chips={})
            for name,r in regions.items():
                ccd=r["ccd"]
                A,B,Q=raw[ccd],inst[ccd],quality[ccd]
                if not A.header["CCDNUM"]==B.header["CCDNUM"]==Q.header["CCDNUM"]==r["detectorNum"]:
                    raise ValueError("Different detector identity")
                if A.header["DETECTOR"]!=B.header["DETECTOR"] or B.shape!=Q.shape:
                    raise ValueError("Different detector serial or DQ footprint")
                a,b,raw_valid,amps,overscan=active(A)
                dx,dy,scores=align(b,B.data)
                placement=(slice(dy,dy+B.shape[0]),slice(dx,dx+B.shape[1]))
                earlier=[A.header["DATASEC"],A.header["DETSEC"]]
                if not np.allclose((dx,dy),(-B.header["LTV1"],-B.header["LTV2"]),atol=0,rtol=0):
                    raise ValueError("Measured alignment differs from LTV")
                vals, amp=sample([a[placement],b[placement],B.data],raw_valid[placement],amps[placement],
                                 B,Q.data,r["geo"][0])
                r["series"][exp]=(vals,amp,Time(ids["DATE-OBS"]))
                info["chips"][name]=dict(ccd=ccd,rawSections=earlier,
                      InstCalDetSec=B.header["DETSEC"],offsetDxDy=[dx,dy],topTwoPerRegistrationStamp=scores,
                      overscan=overscan,jointValid=int(np.isfinite(vals).all(axis=0).sum()))
            validated.append(info)

    previous_pin="03610516699fa947941c38c7bd251af0a58365b4c7314c9c92e7db68b27172aa"
    previous=json.loads(check(raw_dir/"punti-DECam.json",previous_pin).read_bytes())
    nights={"2024-04-19":(1290036,1290037),"2024-04-24":(1292120,1292121)}

    def mask(sky, subset):
        keep=np.logical_and.reduce([np.isfinite(v).all(axis=0) for v,_,_ in subset.values()])
        idx=np.flatnonzero(keep)
        xyz=sky[idx].cartesian.xyz.value.T
        for _,_,when in subset.values():
            sources,_=ns["stellar_positions"](np,table,when)
            keep[idx] &= ns["min_sep"](np,xyz,sources)>6
        return keep

    fields={}
    for name,r in regions.items():
        sky,x,y=r["geo"]
        grouped=r["series"]
        previous_region=previous["fields"][name]
        if (previous_region["x"],previous_region["y"])!=(x.tolist(),y.tolist()):
            raise ValueError("Archived sky grid does not match")
        baseline=mask(sky,grouped)
        for exposure,(signals,_,_) in grouped.items():
            prior=np.asarray(previous_region["epochs"][str(exposure)],dtype=float)
            if not np.array_equal(np.isfinite(prior[0]),baseline):
                raise ValueError("Original support does not reproduce")
            np.testing.assert_allclose(prior[:,baseline],signals[:,baseline],rtol=1e-12,atol=1e-10)
        fields[name]=dict(x=x.tolist(),y=y.tolist(),nPriorCommon=int(baseline.sum()),nights={})
        for day, exposures in nights.items():
            subset={k:grouped[k] for k in exposures}
            for raw,amp,when in subset.values():
                if when.isot.split("T")[0]!=day:
                    raise ValueError("Wrong DECam night")
            retained=mask(sky,subset)
            if np.any(baseline&~retained):
                raise ValueError("Previous four-exposure support not a subset of night support")
            fields[name]["nights"][day]=dict(nPoints=int(retained.sum()),epochs={
                str(exp):[[float(v) if ok else None for v,ok in zip(a,retained,strict=True)]
                          for a in raw]
                for exp,(raw,amp,when) in subset.items()})
    file=dict(schema="BKL046_M20_RAW_INSTCAL_PER_NIGHT_POINTS_V1",
              scienceRawManifestSha256=capture_sha,previousCommonPointSha256=previous_pin,
              order=previous["order"],fields=fields,scientificClosures=0,pixInsightStarted=False)
    with (directory/"punti-per-notte.json").open("x", encoding="utf-8",newline="\n") as out:
        json.dump(file,out,indent=2,allow_nan=False)
        out.write("\n")
    for group,r in fields.items():
        print(group,r["nPriorCommon"],{day:n["nPoints"] for day,n in r["nights"].items()})


if __name__=="__main__":
    main()

