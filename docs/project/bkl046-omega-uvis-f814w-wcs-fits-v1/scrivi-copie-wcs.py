"""Serialize the held-out-qualified Omega FPR corrections in separate FLC copies."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfileobj
import sys

base=Path(__file__).resolve().parent
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
candidate=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-v2")
fpr=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1")
driver=run_path(str(candidate/"verifica-wcs-relativa-omega.py"))
np,fits,WCS,astro=(driver[k] for k in ("np","fits","WCS","astro"))
header_keys=("CRVAL1","CRVAL2","CD1_1","CD1_2","CD2_1","CD2_2","WCSNAME")
name="BKL046-FPR-AFFINE-01"

def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()

def meshes(shape):
    ny,nx=shape
    yy,xx=np.mgrid[32:ny-32:64,32:nx-32:64]
    xy=np.column_stack((xx.ravel(),yy.ravel()))
    even=(np.floor(xy[:,0]/64)+np.floor(xy[:,1]/64)).astype(int)%2==0
    return xy[even],xy[~even]

def corrected(points,coef):
    return points + astro["design"](points)@coef

def adjust(original, params, cd, center):
    result=original.deepcopy()
    result.wcs.cd=cd@(np.eye(2)+params[2:].reshape((2,2))/4096)
    delta=cd@params[:2]
    result.wcs.crval=center+delta/[np.cos(np.deg2rad(center[1])),1]
    result.wcs.set()
    return result

def fit_wcs(original,points,coef):
    params=np.zeros(6)
    sky=original.all_pix2world(points,0)
    target=corrected(points,coef)
    cd=original.wcs.cd.copy()
    center=original.wcs.crval.copy()
    def prediction(x):
        return adjust(original,x,cd,center).all_world2pix(sky,0,quiet=True)
    eps=.02
    for _ in range(4):
        start=prediction(params).ravel()
        basis=np.eye(len(params))*eps
        jacobian=np.column_stack([(prediction(params+e).ravel()-start)/eps for e in basis])
        update,_,rank,_=np.linalg.lstsq(jacobian,target.ravel()-start,rcond=None)
        assert rank==len(params) and np.isfinite(update).all()
        params+=update
    return adjust(original,params,cd,center)

def blocked_hash(path,records):
    hashes=[]
    with path.open("rb") as f:
        for entry in records:
            f.seek(entry["datLoc"])
            left=entry["datSpan"]
            out=sha256()
            while left:
                chunk=f.read(min(left,1024**2))
                assert chunk
                left-=len(chunk)
                out.update(chunk)
            hashes.append(out.hexdigest())
    return hashes

def metrics(values):
    assert np.isfinite(values).all()
    norms=np.linalg.norm(values,axis=1)
    return dict(count=len(norms),median=float(np.median(norms)),p90=float(np.quantile(norms,.9)),
                maximum=float(norms.max()))

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    if not verify:
        (base/"registered").mkdir(exist_ok=True)
    source_receipt=candidate/"inputs.json"
    chips=json.loads(source_receipt.read_bytes())["frames"]
    qual=fpr/"riscontro-astrometria-fpr-v2.json"
    fits_record=json.loads(qual.read_bytes())
    assert fits_record["chipExposurePasses"]==8
    docs={}
    for root,row in chips.items():
        original=source/"flc"/row["file"]
        path=base/"registered"/original.name
        assert digest(original)==row["sha256"]
        if not verify:
            with original.open("rb") as src,path.open("xb") as target:
                copyfileobj(src,target,1024**2)
        with fits.open(original,memmap=False,do_not_scale_image_data=True) as read:
            old_headers=[x.header.copy() for x in read]
            old_data=blocked_hash(original,[h.fileinfo() for h in read])
            if not verify:
                with fits.open(path,mode="update",memmap=False,do_not_scale_image_data=True) as out:
                    for ext in (1,2):
                        image=read["SCI",ext]
                        chip=str(image.header["CCDCHIP"])
                        fit=fits_record["frames"][root]["chips"][chip]
                        assert fit["status"]=="PASS"
                        original_wcs=WCS(image.header,fobj=read)
                        selected,_=meshes(image.shape)
                        new=fit_wcs(original_wcs,selected,np.array(fit["coef"]))
                        hdr=out["SCI",ext].header
                        cd=new.wcs.cd
                        changed=(*new.wcs.crval,cd[0,0],cd[0,1],cd[1,0],cd[1,1],name)
                        for key,value in zip(header_keys,changed,strict=True):
                            hdr[key]=value
                        if "CHECKSUM" in hdr:
                            out["SCI",ext].add_checksum(override_datasum=True)
                    out.flush(output_verify="exception")
            with fits.open(path,memmap=False,do_not_scale_image_data=True) as out:
                assert len(read)==len(out)
                altered=blocked_hash(path,[h.fileinfo() for h in out])
                assert altered==old_data
                image_reports={}
                for hdunum,(before,after) in enumerate(zip(old_headers,(x.header for x in out),strict=True)):
                    if out[hdunum].name!="SCI":
                        assert before==after
                        continue
                    for key in set(header_keys)|{"CHECKSUM"}:
                        before.remove(key,ignore_missing=True)
                        after=after.copy()
                        after.remove(key,ignore_missing=True)
                    assert before==after
                for ext in (1,2):
                    before,after=read["SCI",ext],out["SCI",ext]
                    chip=str(before.header["CCDCHIP"])
                    assert after.header["WCSNAME"]==name
                    w1,w2=WCS(before.header,fobj=read), WCS(after.header,fobj=out)
                    _,holdout=meshes(before.shape)
                    sample=w1.all_pix2world(holdout,0)
                    mapped=w2.all_world2pix(sample,0,quiet=True)
                    expected=corrected(holdout,np.array(fits_record["frames"][root]["chips"][chip]["coef"]))
                    result=metrics(mapped-expected)
                    assert result["maximum"]<=.01,result
                    assert w1.has_distortion and w2.has_distortion
                    image_reports[chip]=result
        assert digest(original)==row["sha256"]
        docs[root]=dict(originalSha256=row["sha256"],registeredSha256=digest(path),
            hduDataSha256=old_data,changedHeaderKeys=list(header_keys),holdoutGrid=image_reports)
    report=dict(sourceReceiptSha256=digest(source_receipt), fprSha256=digest(qual),
        maxAllowedApproximationPx=.01,product="experimental core WCS only",
        metadataChangesReviewed=True,detectorBytesUnchanged=True,files=docs,
        nativePixInsight=False,scientificClosures=0)
    out=base/"riscontro-serializzazione-wcs.json"
    raw=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if verify:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(json.dumps({root:row["holdoutGrid"] for root,row in docs.items()}))

if __name__=="__main__":
    main()

