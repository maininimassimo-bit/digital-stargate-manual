from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys

BASE="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
REFERENCE="2f2af83cce506b3c384af281e8f5535378c7afe9104618e1730c9868452c30cb"
PAMS={
    1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
    2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3",
}
DRAWS=4096
SEED=60461204


def check(path,pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Pin differs: {path.name}")
    return path


def compose(source):
    substitutions={
        '            stamp[name]=dict(meta=meta,':'''            err=hd["ERR",scan["chip"]]
            chip=sci.header["CCDCHIP"]
            if (sci.header["LTV1"],sci.header["LTV2"],sci.header["LTM1_1"],sci.header["LTM2_2"])!=(0.,0.,1.,1.):
                raise ValueError("Nonidentity detector indexing")
            if err.shape!=sci.shape or sci.shape!=MAPS[chip].shape or err.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("ERR or PAM has unexpected shape or units")
            sigma=np.asarray(err.section[index],dtype=np.float64)*err.header.get("BSCALE",1)+err.header.get("BZERO",0)
            if not np.isfinite(sigma[usable]).all() or (sigma[usable]<=0).any():
                raise ValueError("Nonpositive or nonfinite ERR in valid pixels")
            stamp[name]=dict(meta=meta,pam=MAPS[chip].section[index],sigma=np.where(usable,sigma,0),''',
        'input_measure={k:integrate(rate,valid,area,g) for k,g in input_geom.items()}':
        'input_measure={k:integrate(rate,valid,frame["pam"]*nominal_area,g) for k,g in input_geom.items()}',
        '            for radius in radii:\n                raw_values=':
        '''            observe(name,frame,scale,pixfrac,phase,good,grid,input_geom,nominal_area,annulus,basis,coadd)
            for radius in radii:
                raw_values=''',
        'BKL046_N11B_ACS_SAME_APERTURE_AREA_NORMALIZED_V1':'BKL046_N11B_ACS_SAME_APERTURE_STATIC_PAM_V1',
    }
    for old,new in substitutions.items():
        if source.count(old)!=1:
            raise ValueError("Frozen experiment boundary changed")
        source=source.replace(old,new,1)
    return source


def coefficients(geometry,area,valid,np):
    use,fraction=geometry
    if not valid[use][fraction>0].all():
        return None
    result=np.zeros(valid.shape,dtype=np.float64)
    result[use]=fraction*area[use]
    return result.ravel()


def analyse(name,frame,scale,pixfrac,phase,good,grid,input_geom,nominal,annulus,basis,coadd,expected,rng,np):
    valid=frame["weights"]>0
    anchors=[]
    for radius in (.10,.25,.35):
        key=(name,scale,pixfrac,phase,radius)
        row=expected[key]
        a=coefficients(input_geom[radius,48],frame["pam"].astype(np.float64),valid,np)
        b=coefficients(grid[radius,48],np.full(good.shape,scale**2/nominal),good,np)
        if row["status"]!="OK":
            if a is not None and b is not None:
                raise ValueError("Valid apertures no longer match frozen exclusions")
            continue
        if a is None or b is None:
            raise ValueError("Aperture lost support")
        anchors.append((radius,row,a,b))
    a=np.stack([entry[2] for entry in anchors])/frame["exposure"]
    projection=np.stack([entry[3] for entry in anchors])
    transfer=np.zeros((len(anchors),valid.size))
    impulse=np.zeros(valid.shape,dtype="float32")
    for j in np.flatnonzero(valid.ravel()):
        impulse.flat[j]=1
        image,weight=coadd([dict(frame,science=impulse)],scale,pixfrac,"gaia",phase)
        if not np.array_equal(weight>0,good):
            raise ValueError("Impulse support changed")
        transfer[:,j]=projection@np.where(good,image,0).ravel()
        impulse.flat[j]=0

    # Both estimates subtract the same plane fitted on the detector.
    basis=basis.reshape(-1,3)
    annulus=annulus.ravel()
    inverse=np.linalg.pinv(basis[annulus])
    weights=np.concatenate([a,transfer],axis=0)
    weights[:,annulus]-=(weights@basis)@inverse
    np.testing.assert_allclose(weights@basis,0,rtol=0,atol=1e-10)
    reference=weights@frame["science"].ravel()
    centers=np.array([[r[k][1] for _,r,_,_ in anchors] for k in
                      ("detectorAreaNormalizedRate","reconstructionAreaNormalizedRate")])
    np.testing.assert_allclose(reference.reshape(centers.shape),centers,rtol=1e-6,atol=2e-6)

    # Validate the transfer on two held perturbations passed through the exact engine.
    for _ in range(2):
        test=np.where(valid,rng.standard_normal(valid.shape),0).astype("float32")
        fit=np.linalg.lstsq(basis[annulus],test.ravel()[annulus],rcond=None)[0]
        net=np.where(valid,test-(basis@fit).reshape(valid.shape),0).astype("float32")
        image,weight=coadd([dict(frame,science=net)],scale,pixfrac,"gaia",phase)
        np.testing.assert_array_equal(weight>0,good)
        np.testing.assert_allclose(transfer@net.ravel(),projection@np.where(good,image,0).ravel(),rtol=0,atol=1e-6)
        np.testing.assert_allclose(weights@test.ravel(),np.concatenate([a@net.ravel(),transfer@net.ravel()]),
                                   rtol=0,atol=1e-6)

    sigma=frame["sigma"].ravel()
    samples=rng.standard_normal((DRAWS,sigma.size))
    for k,(radius,evidence,_,_) in enumerate(anchors):
        v=weights[[k,len(anchors)+k]]*sigma
        covariance=v@v.T
        x,y=centers[:,k]
        slope=100*np.array([-y/(x*x),1/x])
        paired=float(np.sqrt(slope@covariance@slope))
        independent=float(np.sqrt(slope@np.diag(np.diag(covariance))@slope))
        numerator_sigma=float(np.sqrt(covariance[0,0]))
        if paired<=0 or numerator_sigma<=0:
            raise ValueError("Degenerate aperture uncertainty")
        draws=centers[:,k]+samples@v.T
        if not (draws[:,0]>0).all():
            raise ValueError("Nonpositive reference in Monte Carlo")
        ratios=100*(draws[:,1]/draws[:,0]-1)
        mc_sigma=float(np.std(ratios,ddof=1))
        if abs(mc_sigma/paired-1)>.08:
            raise ValueError("Linear and Monte Carlo uncertainty disagree")
        yield dict(file=name,band=evidence["band"],visit=evidence["visit"],scale=scale,pixfrac=pixfrac,
                   phase=phase,radius=radius,residualPercent=evidence["changePercent"][1],
                   conditionalPairedSigmaPp=paired,conditionalUnpairedSigmaPp=independent,
                   pairedCorrelation=float(covariance[0,1]/np.sqrt(covariance[0,0]*covariance[1,1])),
                   ratioUnpairedToPaired=independent/paired,
                   sourceRateSnr=x/numerator_sigma,
                   mcSigmaPp=mc_sigma,
                   mcPercentileIntervalPercent=[float(z) for z in np.quantile(ratios,[.025,.975])])


def main():
    archive,out,runtime,engine=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits

    pam_root=archive/"BKL046-ACS-PAM-N11B-47Tuc-20261204"
    reference=check(pam_root/"riscontro.json",REFERENCE)
    reference_rows=json.loads(reference.read_bytes())["rows"]
    keys=("file","scale","pixfrac","phase","radius")
    expected={tuple(row[k] for k in keys):row for row in reference_rows}
    if len(expected)!=192:
        raise ValueError("PAM reference grid changed")
    source=check(archive/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"/"verifica.py",BASE)
    findings=[]
    rng=np.random.default_rng(SEED)

    def observe(*args):
        findings.extend(analyse(*args,expected,rng,np))

    with ExitStack() as stack:
        maps={chip:stack.enter_context(fits.open(check(pam_root/f"wfc{chip}_newpam.fits",pin),
            memmap=True))[0] for chip,pin in PAMS.items()}
        sys.argv=[sys.argv[0],str(out),str(runtime),str(engine),str(archive)]
        exec(compile(compose(source.read_text(encoding="utf-8")),str(source),"exec"),
             {"__name__":"__main__","MAPS":maps,"observe":observe})
    replay=json.loads((out/"riscontro.json").read_bytes())["rows"]
    if replay!=reference_rows or len(findings)!=152:
        raise ValueError("PAM replay differs from frozen measurement")
    report=dict(schema="BKL046_N11B_ACS_APERTURE_COVARIANCE_V1",draws=DRAWS,seed=SEED,
                detectorErrorModel="HDU ERR diagonal Gaussian; same SCI realization and detector background for both rates",
                sourceCodeSha256=BASE,referenceReportSha256=REFERENCE,rows=findings,
                scientificClosures=0,nativeExecutions=0)
    with (out/"incertezza.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()

