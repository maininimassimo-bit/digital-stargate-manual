"""Fixed-position three-profile readback of unmatched GO-9433 peaks."""
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PAIRED=BASE/"BKL046-GO9433-coppie-saturazione-fisica-20261203"
PINS={
    "setup":"804149208b08aad11c69ceaa4141273c16dab5ef3b75b31c73eb4cc2f180dee8",
    "previous":"92e2ae9c68cf1286b3857e290d06925a635eca6089c1ea271be291d87afcee10",
    "hsc":"aa7d954b8c5ff16fd85ffaa729382de856d19af46c8f68a6bb4dfe00fa152bc5",
    "psfEngine":"1e3c0ce1d9bc89800f4f249c49d34a1b8852e34fad9f377804eb9b26d4ec978c",
    "psfModel":"6a8d9af2f12d7961686a58c95584faea0132f277eee5592a87412577eca8a892",
}
RADIUS=6
MIN_PIXELS=40


def need(ok,message):
    if not ok:
        raise ValueError(message)


def read(path,key):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],f"Input pin changed: {key}")
    return raw


def main():
    report=Path(sys.argv[1])
    raw=read(PAIRED/"verifica.py","setup")
    setup,marker,_=raw.decode().partition("\nrows = []")
    need(marker,"Frozen setup boundary absent")
    ns={"__name__":"forced_flux","__file__":str(PAIRED/"verifica.py")}
    original=sys.argv
    try:
        sys.argv=[str(PAIRED/"verifica.py"),str(BASE),str(PAIRED),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
        exec(compile(setup,ns["__file__"],"exec"),ns)
    finally:
        sys.argv=original
    np=ns["np"]
    from astropy.io import fits
    engine=ns["scope"]
    recipe=BASE/"DSG-Shared-BKL046-GO14949-ePSF-6f208aaeadf3"/"compare_epsf.py"
    read(recipe,"psfEngine")
    epsf=runpy.run_path(str(recipe))
    model=BASE/"DSG-Shared-BKL046-NGC6341-ePSF-05c71a37d6ea"/"STDPSF_ACSWFC_F606W_SM3.fits"
    psfs=fits.getdata(io.BytesIO(read(model,"psfModel"))).astype(float)
    need(psfs.shape==(90,101,101) and np.isfinite(psfs).all(),"Unexpected ePSF model")
    previous=json.loads(read(BASE/"BKL046-GO9433-picchi-non-associati-20261203"/"riscontro.json","previous"))
    hsc=json.loads(read(BASE/"BKL046-GO9433-picchi-HSC-programmi-indipendenti-20261204"/"riscontro.json","hsc"))
    targets={r["occurrence"]:r["disposition"] for r in hsc["rows"]}
    need(set(targets)=={2,4,8,15,16,21},"Unexpected science selection")
    known={tuple(row["sourceOrdinals"]):row for row in ns["short_pairs"]}
    short_data={}
    for visit,(short,*_) in ns["p"]["visits"].items():
        short_data[visit]=engine["read"](short,10)

    def geometry(r,visit):
        pair=known[tuple(r["pair"])]
        src=r["visit"]
        a,b=[pair[v]["points"] for v in (src,visit)]
        chip=b[0]["extension"]
        need(chip==b[1]["extension"] and a[0]["extension"]==a[1]["extension"],"Mixed chip")
        position=np.asarray(r["sameVisitShort"]["targetPixel"])
        if src!=visit:
            w0=short_data[src][a[0]["extension"]][2]
            w1=short_data[visit][chip][2]
            relative=w1.all_world2pix(w0.all_pix2world([position,a[0]["measuredCenter"]],0),0,
                                     quiet=True,maxiter=30,tolerance=1e-5)
            position=np.asarray(b[0]["measuredCenter"])+relative[0]-relative[1]
        return chip,np.array([b[0]["measuredCenter"],b[1]["measuredCenter"],position])

    def fit(spec,centres,exposure):
        sci,dq,_,chip,err=spec
        pixels,flags,sigma=[engine["stamp"](plane,centres[0]) for plane in (sci,dq,err)]
        if pixels is None or not np.isfinite(centres).all():
            return dict(state="EDGE")
        origin=np.rint(centres[0])
        x=origin[0]+engine["xx"]
        y=origin[1]+engine["yy"]
        distance=np.array([(x-xy[0])**2+(y-xy[1])**2 for xy in centres])
        use=(distance.min(axis=0)<=RADIUS**2)&(flags==0)&np.isfinite(pixels)&np.isfinite(sigma)&(sigma>0)
        for c in centres:
            use&=(x-c[0]>=-12.5)&(x-c[0]<12.5)&(y-c[1]>=-12.5)&(y-c[1]<12.5)
        n=int(use.sum())
        if n<MIN_PIXELS:
            return dict(state="INSUFFICIENT",pixels=n)
        columns=[epsf["sample"](np,epsf["psf_at"](np,psfs,c,chip),(x-c[0])[use],(y-c[1])[use]) for c in centres]
        diagonal=sigma[use].astype(float)
        data=pixels[use]/diagonal
        w=np.column_stack((*columns,np.ones(n),(x-origin[0])[use]/6,(y-origin[1])[use]/6))/diagonal[:,None]
        norms=np.linalg.norm(w,axis=0)
        if min(norms)<=0:
            return dict(state="RANK",pixels=n)
        design=w/norms
        beta,_,rank,sing=np.linalg.lstsq(design,data,rcond=None)
        null=design[:,[0,1,3,4,5]]
        b0,_,rank0,_=np.linalg.lstsq(null,data,rcond=None)
        if rank!=6 or rank0!=5:
            return dict(state="RANK",pixels=n)
        cov=np.linalg.inv(design.T@design)
        factor=engine["pams"][chip][round(centres[2][1]),round(centres[2][0])]/exposure
        amp=float(beta[2]*factor/norms[2])
        err_rate=float(np.sqrt(cov[2,2])*factor/norms[2])
        alternative=float(np.sum((data-design@beta)**2))
        baseline=float(np.sum((data-null@b0)**2))
        return dict(state="MEASURED",pixels=n,signedElectronsPerSecond=amp,diagonalErrorElectronsPerSecond=err_rate,
                    nominalAmpOverDiagonalError=amp/err_rate,deltaDiagonalChiSquare=baseline-alternative,
                    reducedDiagonalChiSquare=alternative/(n-6),condition=float(sing[0]/sing[-1]))

    records=[]
    for visit,(short,*longs) in ns["p"]["visits"].items():
        inputs={}
        for i,source in enumerate(longs):
            reg=ns["baseline"]["registration"][visit] if i==0 else ns["repeat"]["registration"][source]
            need(max(x["heldOutP90Px"] for x in reg.values())<=.75,"Stored alignment outside tolerance")
            inputs[source]=(engine["read"](source,340),reg)
        for index,kind in sorted(targets.items()):
            r=previous["rows"][index-1]
            chip,centres=geometry(r,visit)
            levels=[dict(exposure=short,seconds=10,**fit(short_data[visit][chip],centres,10))]
            for exposure,(images,reg) in inputs.items():
                from_wcs=short_data[visit][chip][2]
                to_wcs=images[chip][2]
                guess=to_wcs.all_world2pix(from_wcs.all_pix2world(centres,0),0,
                                            quiet=True,maxiter=30,tolerance=1e-5)
                guess+=np.asarray(reg[str(chip)]["translationPx"])
                levels.append(dict(exposure=exposure,seconds=340,**fit(images[chip],guess,340)))
            records.append(dict(occurrence=index,evidenceClass=kind,visit=visit,measurements=levels))
        del inputs

    summary={}
    for kind in sorted(set(targets.values())):
        groups=[row for row in records if row["evidenceClass"]==kind]
        summary[kind]={}
        for seconds in (10,340):
            rows=[r for row in groups for r in row["measurements"] if r["seconds"]==seconds and r["state"]=="MEASURED"]
            rates=[r["signedElectronsPerSecond"] for r in rows]
            summary[kind][str(seconds)]=dict(measured=len(rows),positive=sum(v>0 for v in rates),
                 nominalAbove3=sum(r["nominalAmpOverDiagonalError"]>=3 for r in rows),
                 medianElectronsPerSecond=float(np.median(rates)) if rates else None,
                 medianReducedDiagonalChiSquare=float(np.median([r["reducedDiagonalChiSquare"] for r in rows])) if rows else None)
    data=dict(schema="BKL046_GO9433_FORCED_THREE_PROFILE_DIAGNOSTIC_V1",pins=PINS,
              summary=summary,records=records,restrictedToCommonEpsfInterpolationDomain=True,fullNoiseCovarianceQualified=False,
              falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    with report.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(data,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(summary))


if __name__=="__main__":
    main()