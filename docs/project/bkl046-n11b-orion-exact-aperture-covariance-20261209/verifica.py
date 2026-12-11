"""Extract output-plane aperture variance during the pinned N11B basis replay."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


def patch(code, token, replacement):
    if code.count(token) != 1:
        raise ValueError(f"Frozen instrumentation boundary changed: {token}")
    return code.replace(token,replacement,1)


archive,runtime,engine,out=map(Path,sys.argv[1:])
prior=archive/"BKL046-N11B-ACS-Drizzle-covarianza-apertura-20261204"
source=prior/"verifica.py"
pin="e929f64bd29ee82fc77b6b01253f24b1538d2fc84c8225649bc2713ac16188a2"
prior_report="c71716da1c3bcb35df22ea63769f09aaaa6ef78a05c2aaae fc13a00f615973f2".replace(" ","")
code=source.read_bytes()
if sha256(code).hexdigest()!=pin or sha256((prior/"incertezza.json").read_bytes()).hexdigest()!=prior_report:
    raise ValueError("Frozen N11B source or result changed")
code=code.decode()
code=patch(code,'    for j in np.flatnonzero(valid.ravel()):','''    use_aperture=any(radius<=.25 for radius,_,_,_ in anchors)
    if use_aperture:
        gy,gx=np.mgrid[-27:28,-27:28]
        ring=(np.hypot(gx-phase,gy-phase)*scale>=.55)&(np.hypot(gx-phase,gy-phase)*scale<=.70)&good
        bg=np.stack([np.ones(good.size),gx.ravel(),gy.ravel()],axis=-1)
        if int(ring.sum())<40 or np.linalg.matrix_rank(bg[ring.ravel()])!=3:
            raise ValueError("Insufficient frozen output-plane background")
        rows=[(rad,row,c) for coef,(rad,row,_,c) in zip(projection,anchors,strict=True) if rad<=.25]
        contrasts=np.stack([c for _,_,c in rows])
        contrasts[:,ring.ravel()]-=(contrasts@bg)@np.linalg.pinv(bg[ring.ravel()])
        np.testing.assert_allclose(contrasts@bg,0,rtol=0,atol=1e-10)
        keep=np.any(contrasts!=0,axis=0)
        c=contrasts[:,keep]
        diagonal=np.zeros(int(keep.sum()))
        complete=np.zeros(len(rows))
    err=frame["sigma"].ravel()
    for j in np.flatnonzero(valid.ravel()):''')
code=patch(code,'        impulse.flat[j]=0','''        if use_aperture:
            response=image.ravel()[keep].astype(float)*err[j]
            diagonal+=response**2
            complete+=(c@response)**2
        impulse.flat[j]=0
    if use_aperture:
        for index,(radius,row,_) in enumerate(rows):
            diag=float(np.sqrt((c[index]**2)@diagonal))
            sd=float(np.sqrt(complete[index]))
            if not (diag>0 and sd>0):
                raise ValueError("Degenerate covariance")
            outputs.append(dict(file=name,band=row["band"],visit=row["visit"],scaleArcsec=scale,pixfrac=pixfrac,
                                phase=phase,radius=radius,outputAnnulusPixels=int(ring.sum()),
                                diagonal=diag,complete=sd,ratio=sd/diag))''')
outputs=[]
saved=sys.argv
with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
    try:
        sys.argv=[str(source),str(archive),tmp,str(runtime),str(engine)]
        exec(compile(code,str(source),"exec"),dict(__name__="__main__",outputs=outputs))
    finally:
        sys.argv=saved
    if sha256((Path(tmp)/"incertezza.json").read_bytes()).hexdigest()!=prior_report:
        raise ValueError("Pre-existing N11B noise analysis was not reproduced")
if len(outputs)!=128:
    raise ValueError("Frozen two-radius grid differs")
report=dict(schema="BKL046_N11B_EXACT_OUTPUT_PLANE_COVARIANCE_V1",priorReproduced=True,sourceSha256=pin,
            priorReportSha256=prior_report,results=outputs,detectorCovarianceMeasured=False,nativeExecutions=0,
            scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as handle:
    json.dump(report,handle,indent=2,sort_keys=True,allow_nan=False)
    handle.write("\n")

