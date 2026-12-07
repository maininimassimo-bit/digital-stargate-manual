"""Check the June/July raw ZTF noise contrast on joint DQ-zero sky support."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE = Path(__file__).resolve().parent
DATA = Path(r"U:\coordinatore-r4-bkl046\BKL046-ZTF-Raw-Rumore-DQ-20261207")
BASE = HERE.parent
FIRST = "20180622292558"
SECOND = "20180709251007"
CCDS = (8,12,14,15)
CORE = 128
CELL = 2*CORE
PINS = {
    "rawSources":("BKL046-ZTF-M20-Raw-Controlli-20261207/inputs.json","376e32f19ac1a2a062c629d1166d2967ac3b7020211a192d145ae22cec3e121b"),
    "rawLoader":("BKL046-ZTF-M20-Raw-Controlli-20261207/misura.py","808793b4196d699a3b3b7c42fea4471fec553d07d344738090391270d8c01c0a"),
    "noiseLoader":("BKL046-ZTF-Raw-Rumore-Controlli-20261207/misura.py","e67d78801c53a63595e07fd7bc9b5400ae970002caf8e45e98ebb6c7bdcae14f"),
    "controls":("BKL046-ZTF-M20-Controllo-Contemporaneo-20261207/simultaneo/acquisizione-verificata.json",
                "72e7d371638278b27e763d8e58cf5c0c313388f3fc01613a710d53903fa4ba20"),
    "wcs":("BKL046-ZTF-Flat-Substitution-20261207/misura.py","596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca"),
}
ANCHOR = DATA.parent/"BKL046-MARS-ZTF-notti-indipendenti-20261206"
ANCHOR_PIN = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"


def check(ok,message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(value).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    check(digest(value)==sha,f"Input changed: {path.name}")
    return value


def store(path,value):
    with path.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(value,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


def name(ref,ccd):
    return f"ztf_{ref}_000282_zr_c{ccd:02d}_o_q1_mskimg.fits"


def value_mask(raw,ref,ccd,fits,np):
    with fits.open(BytesIO(raw),memmap=False) as ff:
        ff.verify("exception")
        data,h=ff[0].data,ff[0].header
        check(h["ORIGNAME"]==name(ref,ccd).replace("_q1_mskimg","") and h["FIELDID"]==282
              and h["FILTERID"]==2 and data.shape==(3080,3072)
              and np.issubdtype(data.dtype,np.integer),"DQ image identity or type differs")
        return data,h


def freeze(fits,np):
    records=[]
    for ref in (FIRST,SECOND):
        for ccd in CCDS:
            file=name(ref,ccd)
            published=DATA/file
            partial=DATA/(file+".partial")
            check(partial.exists()!=published.exists(),"Ambiguous download state")
            raw=(partial if partial.exists() else published).read_bytes()
            data,h=value_mask(raw,ref,ccd,fits,np)
            check(len(raw)==18941760 and np.count_nonzero(data==0)>0,"DQ data incomplete")
            records.append(dict(ref=ref,ccd=ccd,file=file,obsjd=h["OBSJD"],bytes=len(raw),sha256=digest(raw),
                                url=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2018/{ref[4:8]}/{ref[8:]}/{file}"))
    for entry in records:
        partial=DATA/(entry["file"]+".partial")
        if partial.exists():
            read(partial,entry["sha256"])
            partial.rename(DATA/entry["file"])
    store(HERE/"inputs.json",dict(images=records))


def science_cutouts():
    rows=json.loads(read(ANCHOR/"acquisizione-v3.json",ANCHOR_PIN))["inputs"]
    selected={(r["referenceId"],8):(ANCHOR/"ritagli"/r["path"],r["sha256"]) for r in rows
              if r["referenceId"] in (FIRST,SECOND) and r["role"]=="science"}
    relative,sha=PINS["controls"]
    controls=BASE/relative
    for row in json.loads(read(controls,sha))["cutouts"]:
        if row["exposure"] in (FIRST,SECOND) and row["role"]=="sciimg":
            selected[(row["exposure"],row["ccd"])]=(controls.parent/"ritagli"/row["name"],row["sha256"])
    check(set(selected)=={(ref,ccd) for ref in (FIRST,SECOND) for ccd in CCDS},"Missing science cutout")
    return selected


def raw_orientation(values,dq,science,x,y,np):
    h,w=science.shape
    valid=(dq[y:y+h,x:x+w]==0)&np.isfinite(science)
    mask=(valid[1:]&valid[:-1])[::3,::3]
    target=np.diff(science,axis=0)[::3,::3][mask].clip(-500.,500.)
    scores=[]
    for direction in (values,values[:,::-1],values[::-1],values[::-1,::-1]):
        gradient=np.diff(direction[y:y+h,x:x+w],axis=0)[::3,::3][mask].clip(-500.,500.)
        check(gradient.size>=500,"Insufficient DQ-zero gradient samples")
        scores.append(float(np.corrcoef(gradient,target)[0,1]))
    check(np.isfinite(scores).all() and scores[0]>=.85 and scores[0]-max(scores[1:])>=.5,
          f"Unverified raw/DQ orientation: {scores}")
    return scores


def setup(record,source,cut,apis,fits,WCS,np):
    raw_api,noise,wcs_api=apis
    ref,ccd=record["ref"],record["ccd"]
    raw=read(raw_api["paths"](ref,ccd),source["sha256"])
    obs,amp,image,strip=raw_api["read_quadrant"](raw,ref,ccd,fits,np)
    check(abs(obs-source["obsjd"])<1e-8 and amp==source["amplifier"],"Raw metadata differs")
    dq,h=value_mask(read(DATA/record["file"],record["sha256"]),ref,ccd,fits,np)
    check(abs(h["OBSJD"]-obs)<1e-8,"Raw and mask time differs")
    pixels,ch=fits.getdata(BytesIO(read(*cut)),header=True,memmap=False)
    check(ch["ORIGNAME"]==h["ORIGNAME"] and ch["CCDID"]==ccd and ch["QID"]==1
          and abs(ch["OBSJD"]-obs)<1e-8,"Science cutout lineage differs")
    x,y,deviation=wcs_api["offset_from_wcs"](h,ch,pixels.shape,WCS,np)
    image=image.astype(float)
    alignment=raw_orientation(image,dq,pixels.astype(float),x,y,np)
    step,sstep,gain=noise["step_and_gain"](raw,fits,np)
    _,old=noise["measure"](image,strip,step,sstep,gain,np)
    centered=image-np.median(strip,axis=1)[:,None]
    return dict(raw=image,centered=centered,good=(dq==0),wcs=WCS(h).celestial,step=step,gain=gain,
                electronic={axis:values["electronic"] for axis,values in old.items()},
                identity=dict(ref=ref,ccd=ccd,originXY0=[x,y],cutoutVerificationArcsec=deviation,
                              gradientCorrelations=alignment,rawSha256=source["sha256"],
                              maskSha256=record["sha256"],scienceCutoutSha256=cut[1]))


def aligned_cells(first,second,np):
    grid=np.arange(256,2817,256)
    ay,ax=np.meshgrid(grid,grid,indexing="ij")
    ax,ay=ax.ravel(),ay.ravel()
    bx,by=second["wcs"].world_to_pixel(first["wcs"].pixel_to_world(ax,ay))
    for u,v,ex,ey in zip(ax,ay,bx,by,strict=True):
        if not np.isfinite([ex,ey]).all():
            continue
        x,y=round(float(ex)),round(float(ey))
        if not(CORE<=x<=3072-CORE and CORE<=y<=3080-CORE):
            continue
        dx,dy=np.meshgrid(np.array([-CORE,0,CORE-1]),np.array([-CORE,0,CORE-1]))
        sx,sy=second["wcs"].world_to_pixel(first["wcs"].pixel_to_world(u+dx,v+dy))
        residual=float(np.max(np.hypot(sx-(x+dx),sy-(y+dy))))
        if np.isfinite(residual):
            yield (slice(v-CORE,v+CORE),slice(u-CORE,u+CORE)),(slice(y-CORE,y+CORE),slice(x-CORE,x+CORE)),residual


def pair_variance(data,mask,axis,mad_scale,np):
    a,b=(np.s_[1::2,:],np.s_[::2,:]) if axis=="vertical" else (np.s_[:,1::2],np.s_[:,::2])
    selected=mask[a]&mask[b]
    if selected.sum()<.25*(CELL*CELL//2):
        return None
    diff=(data[a]-data[b])[selected]
    return float((mad_scale*np.median(np.abs(diff-np.median(diff))))**2/2),int(selected.sum())


def trial(first,second,cut_a,cut_b,mask,direction,mad_scale,np):
    signal_a=float(np.median(first["centered"][cut_a][mask]))
    signal_b=float(np.median(second["centered"][cut_b][mask]))
    expected=signal_a/first["gain"]-signal_b/second["gain"]
    if expected<=0:
        return None
    kind="raw" if direction=="horizontal" else "centered"
    a=pair_variance(first[kind][cut_a],mask,direction,mad_scale,np)
    b=pair_variance(second[kind][cut_b],mask,direction,mad_scale,np)
    if a is None or b is None:
        return None
    check(a[1]==b[1],"Pair support differs")
    quantization_delta=(first["step"]**2-second["step"]**2)/12
    overscan_delta=first["electronic"][direction]-second["electronic"][direction]
    excess=a[0]-b[0]-quantization_delta-overscan_delta
    return excess,expected,excess/expected,a[1]


def supported_cells(first,second,axes,np):
    cells=dict(horizontal=[],vertical=[])
    accepted=Counter()
    unmasked=np.ones((CELL,CELL),dtype=bool)
    for cut_a,cut_b,residual in aligned_cells(first,second,np):
        accepted["geometricallyMapped"]+=1
        if residual>2:
            continue
        accepted["withinTwoPixels"]+=1
        common=first["good"][cut_a]&second["good"][cut_b]
        if common.mean()<.5:
            continue
        accepted["commonDqZeroCells"]+=1
        for direction in cells:
            cleaned=trial(first,second,cut_a,cut_b,common,direction,axes["MAD_SCALE"],np)
            whole=trial(first,second,cut_a,cut_b,unmasked,direction,axes["MAD_SCALE"],np)
            if cleaned is not None and whole is not None:
                cells[direction].append((*cleaned,*whole,residual))
    report={}
    for axis,values in cells.items():
        check(len(values)>=20,f"Too few joint DQ cells in {axis}: {accepted}")
        array=np.array(values)
        report[axis]=dict(cells=len(values),positiveCellCount=int((array[:,0]>0).sum()),
                          excessVarianceP10P50P90Dn2=np.percentile(array[:,0],[10,50,90]).tolist(),
                          expectedShotVarianceP10P50P90Dn2=np.percentile(array[:,1],[10,50,90]).tolist(),
                          excessToExpectedShotRatioP10P50P90=np.percentile(array[:,2],[10,50,90]).tolist(),
                          sameCellsUnmaskedExcessVarianceP10P50P90Dn2=np.percentile(array[:,4],[10,50,90]).tolist(),
                          sameCellsUnmaskedRatioP10P50P90=np.percentile(array[:,6],[10,50,90]).tolist(),
                          pairedDqChangeInExcessP10P50P90Dn2=np.percentile(array[:,0]-array[:,4],[10,50,90]).tolist(),
                          largestMatchResidualPx=float(array[:,8].max()),minIndependentAdjacentPairs=int(array[:,3].min()))
    return dict(support=dict(accepted),orientation=report)


def main(output,fits,WCS,np):
    mask_manifest=(HERE/"inputs.json").read_bytes()
    masks=json.loads(mask_manifest)["images"]
    check([(m["ref"],m["ccd"]) for m in masks]==[(ref,ccd) for ref in (FIRST,SECOND) for ccd in CCDS],
          "Unexpected mask manifest")
    paths={}
    for label,(relative,sha) in PINS.items():
        paths[label]=BASE/relative
        read(paths[label],sha)
    sources={(row["ref"],row["ccd"]):row for row in json.loads(paths["rawSources"].read_bytes())["raw"]}
    apis=[runpy.run_path(str(paths[key])) for key in ("rawLoader","noiseLoader","wcs")]
    cuts=science_cutouts()
    reports=[]
    for ccd in CCDS:
        prepared=[]
        for mask in masks:
            if mask["ccd"]==ccd:
                key=mask["ref"],ccd
                prepared.append(setup(mask,sources[key],cuts[key],apis,fits,WCS,np))
        first,second=prepared
        reports.append(dict(ccd=ccd,images=[p["identity"] for p in prepared],
                            **supported_cells(first,second,apis[1],np)))
    store(output,dict(schema="BKL046_ZTF_RAW_NOISE_JOINT_DQ_SKY_V2",maskManifestSha256=digest(mask_manifest),
                      sourceSha256={label:sha for label,(_,sha) in PINS.items()},anchorSha256=ANCHOR_PIN,
                      bright=FIRST,quiet=SECOND,results=reports,nativeExecutions=0,scientificClosures=0,
                      usesResampling=False,physicalCauseEstablished=False))


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    import numpy as np
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    check(np.__version__=="2.3.5" and astropy.__version__=="7.2.0","Scientific runtime differs")
    if sys.argv[1:] == ["freeze"]:
        freeze(fits,np)
    else:
        main(Path(sys.argv[1]),fits,WCS,np)
