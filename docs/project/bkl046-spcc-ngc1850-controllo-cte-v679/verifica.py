"""Compare the Y-CTE kernel's local response with a real, matched HST FLT/FLC pair."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys
import types

RAW_SHA = "0a80a10eaad022c414b6acfca6b00aed2e1c65bcd1316d3e421385af7f2e1c0f"
FLT_SHA = "6b668ebd8b2c236f682a1b3346b6674361c9c31776ba94dc4b01aed26ddd5fa9"
FLC_SHA = "366111206bad8e70c42c4bbf0ebe48e9e57e109f567946b8f3775a6b9cc11a80"
V673_SHA = "1cef602d3258b747b29f10209bd057d5e8b6d638e8f8fc13c251886bb40873d8"
V678_SCRIPT = "3b5cc6cedf7fce021d532a63c64df0bd892df3f2e4c9c697d1000855e6eea597"
FILES = {
    "zcv2057ni_bic.fits": "15e18961fb9de29467c74592da5317230df0828c0ea22c5daad3adfa1f58a566",
    "7b819164i_drk.fits": "88a49e7a406ca61d7dd905f42bd4679dab306a6f8068ac2ff7f4bddbdb34a1d9",
    "7b82049bi_dkc.fits": "79f20c7fe8036ae5864992f887dee62178411b3ae22027d97cb20a0aa9196326",
    "zcv2054di_pfl.fits": "a506c6c7bf773b4e9c176554b3f92a3c3b5257395a81e7034b87350f19a627a2",
    "resistmean-v679.dll": "9d81748a09d7ae4f9ea7706fe015f541d8da18d776544894f70583e5625e1367",
}


def check(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def sci(hdus, ny, nx, ltv, *, reference_imset=False):
    hdu, = (h for h in hdus if h.name=="SCI" and (h.header["EXTVER"]==1 if reference_imset else h.header.get("CCDCHIP")==2))
    if hdu.shape!=(ny,nx) or (hdu.header["LTV1"],hdu.header["LTV2"])!=ltv:
        raise ValueError("Detector coordinate mismatch")
    return hdu


def resistant_mean(dll, prebias):
    # findPostScanBias loops over columns, then rows, stopping at sample 55377.
    values=np.ascontiguousarray(prebias[:2051,2075:2103].T,dtype=np.float32).ravel()[:55377]
    stats=[c.c_float() for _ in range(4)]
    fn=dll.resistmean
    fn.argtypes=[np.ctypeslib.ndpointer(np.float32,flags="C_CONTIGUOUS"),
                 c.c_int,c.c_float,*([c.POINTER(c.c_float)]*4)]
    fn.restype=c.c_int
    if len(values)!=55377 or fn(values,len(values),7.5,*(c.byref(x) for x in stats)):
        raise ValueError("Failed resistant mean")
    return stats[0].value,stats[1].value


def aperture(img, core, sky):
    return float(np.sum(img[core]-np.median(img[sky]),dtype=np.float64))


def main(root, work, dll_directory):
    v678=root/"BKL046-SPCC-NGC1850-nucleo-cte-v678"
    v673=root/"BKL046-SPCC-NGC1850-coppie-cte-v673"
    v672=root/"BKL046-SPCC-NGC1850-ripetizioni-v672"
    v670=root/"BKL046-SPCC-NGC1850-CTE-v670"
    kernel=types.ModuleType("frozen_kernel")
    path=check(v678/"verifica.py",V678_SCRIPT)
    exec(compile(path.read_bytes(),"v678","exec"),kernel.__dict__)
    kernel.np,kernel.fits=np,fits
    model=kernel.Model(dll_directory/"cte_core.dll",kernel.tables(v678/"54l1347ei_cte.fits"))
    stat_dll=c.CDLL(str(check(dll_directory/"resistmean-v679.dll",FILES["resistmean-v679.dll"])))
    pairing=json.loads(check(v673/"riscontro.json",V673_SHA).read_text(encoding="utf-8"))
    data=next(x for x in pairing["pairs"] if x["dataset"]=="icza01bbq")
    with fits.open(check(v678/"icza01bbq-raw.fits",RAW_SHA),memmap=False) as raw, fits.open(
            check(work/"zcv2057ni_bic.fits",FILES["zcv2057ni_bic.fits"]),memmap=False) as bias:
        prebias=sci(raw,2070,4206,(25,0)).data.astype(np.float32)-sci(bias,2070,4206,(25,0),reference_imset=True).data.astype(np.float32)
        h=raw[0].header
        assert h["BIACFILE"]=="iref$zcv2057ni_bic.fits" and h["CCDAMP"]=="ABCD"
        ccdgain=float(h["CCDGAIN"])
        overscan,sigma=resistant_mean(stat_dll,prebias)
    simple_columns = sorted({col for row in data["records"]
                             for col in range(round(row["x"])-9,round(row["x"])+10)})
    loc={x:i for i,x in enumerate(simple_columns)}
    assert max(simple_columns)+25<2073 and min(simple_columns)>=0
    original=(prebias[:,np.asarray(simple_columns)+25]-np.float32(overscan))*np.float32(ccdgain)
    with fits.open(check(v673/"icza01bbq-flt.fits",FLT_SHA),memmap=False) as flt, fits.open(
            check(v672/"icza01bbq-flc.fits",FLC_SHA),memmap=False) as flc:
        h1,h2=flt[0].header,flc[0].header
        assert h1["ROOTNAME"]==h2["ROOTNAME"]=="icza01bbq"
        assert h1["PCTECORR"]=="PERFORM" and h2["PCTECORR"]=="COMPLETE" and h2["CTEDIR"]=="NONE"
        assert h1["FLSHFILE"]==h2["FLSHFILE"] and h1["PHTRATIO"]==h2["PHTRATIO"] and h1["BIASFILE"]==h2["BIASFILE"]
        assert h2["PCTETAB"].endswith("54l1347ei_cte.fits")
        assert all(h2[k]==model.config[k] for k in ("PCTENFOR","PCTENPAR","PCTETRSH"))
        factors=model.scale(h2["EXPSTART"])
        if abs(factors[2047]-h2["PCTEFRAC"])>1e-8:
            raise ValueError("Date scaling mismatch")
        restored=model.restore(original,factors,h2["PCTERNOI"])
        delta_cte=(restored-original)[:2051,:].astype(np.float64)/ccdgain
        del original,restored
        def select_ref(folder,name):
            with fits.open(check(folder/name,FILES[name]),memmap=False) as img:
                return sci(img,2051,4096,(0,0)).data[:,simple_columns].astype(np.float64)
        dark=select_ref(work,h1["DARKFILE"].split("$")[-1])
        dkc=select_ref(work,h2["DRKCFILE"].split("$")[-1])
        flat=select_ref(v670,h1["PFLTFILE"].split("$")[-1])
        # Average gain equals amp C gain in the commanded offset 3 CCDTAB row.
        gain=float(h1["ATODGNC"])
        delta_bias=h2["BIASLEVC"]-h1["BIASLEVC"]
        mapped=(gain*(delta_cte-delta_bias)-(dkc-dark)*h1["EXPTIME"])*h1["PHTRATIO"]/flat
        s1,s2=(sci(img,2051,4096,(0,0)).data[:,simple_columns].astype(np.float64) for img in (flt,flc))
        masks=(flt["DQ",1].data[:,simple_columns]==0)&(flc["DQ",1].data[:,simple_columns]==0)
        result=[]
        for row in data["records"]:
            x,y=row["x"],row["y"]
            xi,yi=round(x),round(y)
            xs=np.arange(xi-9,xi+10)
            ys=np.arange(yi-9,yi+10)
            xy=np.ix_(ys,[loc[n] for n in xs])
            radii=(xs[None,:]-x)**2+(ys[:,None]-y)**2
            core=(radii<=9)
            ring=(radii>=36)&(radii<=81)
            sky=ring&masks[xy]
            doc=dict(sourceId=row["sourceId"],apertureClean=bool(masks[xy][core].all()),
                     skyUsed=int(sky.sum()),skyTotal=int(ring.sum()))
            if doc["apertureClean"] and sky.sum()>=0.75*ring.sum():
                a,b,p=(aperture(arr,core,sky) for arr in (s1[xy],s2[xy],s1[xy]+mapped[xy]))
                measured=b/a-1
                predicted=p/a-1
                doc.update(archiveCorrectionFraction=measured,modelCorrectionFraction=predicted,
                           absoluteDifferenceFraction=abs(measured-predicted))
            result.append(doc)
        clean_residual=(s1+mapped-s2)[masks]
        print(json.dumps(dict(schema="BKL046-WFC3-YCTE-archival-control-v679",dataset="icza01bbq",
                              selectedColumnCount=len(simple_columns),postScanBiasDN=overscan,postScanSigmaDN=sigma,
                              archivedReadnoiseElectrons=h2["PCTERNOI"],biasLevelDifferenceDN=delta_bias,
                              pixelResidualP05P50P95Electrons=np.quantile(clean_residual,[.05,.5,.95]).tolist(),
                              meanBiasLevelUsedForFinalDifference=True,sourceApertures=result,
                              original2010ImagesCorrected=False,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[4])
    import numpy as np
    from astropy.io import fits
    main(*(Path(x) for x in sys.argv[1:4]))
