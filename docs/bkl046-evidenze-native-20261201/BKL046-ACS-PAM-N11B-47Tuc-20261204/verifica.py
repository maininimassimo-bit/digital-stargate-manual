from hashlib import file_digest,sha256
import contextlib
import json
from pathlib import Path
import runpy
import sys
import warnings
import zipfile

PAM_HASHES={1:"025d0f14433531e68eb855f478d3728b6ed4a345dbfd2afb71277140baa31f9c",
            2:"e372a9f1e4409531422b3679b58073967584244de46fcfc27b1a190bf6b005a3"}
WHEEL="stsci_skypac-1.0.12-py3-none-any.whl"
WHEEL_HASH="a93c7c6c8e65f617ddaf7a863f2919fa30d7279fad7c0fd11a36825bba374675"
DEPENDENCIES={
    "stwcs-1.7.7-py3-none-any.whl":"ba14d35cd581ca614a9e07d6c34d6958181ed96f118dfea8d361098b93deb90c",
    "stsci_tools-4.3.1-py3-none-any.whl":"1c46a155ae344a881ec5235d528beb7ba141fc726661a56efc1363d8c37f20a3",
}
OLD_HASH="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
OLD_RESULT="e6c2b9b29051dcac85f1977bba434b5d58a8ec6560c8756ce74cc857d826b45e"
INDEPENDENT_PIN="ae5e5efc7bfa9baeed0bed785cc698cc0e73ad707b423627bec2a641fdc93e1e"

def check(path,pin):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Pin differs: {path.name}")
    return path

def main():
    archive,assets,output,runtime,packages,drizzle=map(Path,sys.argv[1:])
    sys.path[:0]=[str(runtime),str(packages)]
    import numpy as np
    from astropy.io import fits
    from stwcs.wcsutil import HSTWCS

    with zipfile.ZipFile(check(assets/WHEEL,WHEEL_HASH)) as wheel:
        module_bytes=wheel.read("stsci/skypac/pamutils.py")
    pam_module=packages/"stsci/skypac/pamutils.py"
    if pam_module.read_bytes()!=module_bytes:
        raise ValueError("PAM implementation differs")
    for filename,pin in DEPENDENCIES.items():
        with zipfile.ZipFile(check(assets/filename,pin)) as wheel:
            for name in wheel.namelist():
                if name.endswith(".py") and ".dist-info/" not in name:
                    if (packages/name).read_bytes()!=wheel.read(name):
                        raise ValueError(f"Runtime source differs: {name}")
    pam_from_wcs=runpy.run_path(str(pam_module))["pam_from_wcs"]

    def aligned_header(h):
        if (h.get("LTV1"),h.get("LTV2"),h.get("LTM1_1"),h.get("LTM2_2"))!=(0.,0.,1.,1.):
            raise ValueError("Nonidentity detector indexing")
        if h["CCDCHIP"] not in PAM_HASHES:
            raise ValueError("Unexpected detector chip")

    def summary(a):
        if len(a)==0 or not np.isfinite(a).all():
            raise ValueError("Empty or invalid differences")
        return [float(v) for v in (np.min(a),np.median(a),np.max(a))]

    independent=runtime.parent/"BKL046-ACS11677-F814W-10s-v1"
    manifest=json.loads(check(independent/"impronte-f814w-11677-10s.json",INDEPENDENT_PIN).read_bytes())
    independent_rows=[]
    for row in sorted((r for r in manifest["inventory"].values() if r["seconds"]==10),key=lambda entry:entry["file"]):
        with fits.open(check(independent/"flc"/row["file"],row["sha256"]),memmap=True) as hd:
            if (hd[0].header["INSTRUME"],hd[0].header["DETECTOR"])!=("ACS","WFC"):
                raise ValueError("Unexpected instrument")
            for version in (1,2):
                sci=hd["SCI",version]
                aligned_header(sci.header)
                height,width=sci.shape
                y,x=np.meshgrid(np.linspace(80,height-81,12,dtype=int),
                                np.linspace(80,width-81,24,dtype=int),indexing="ij")
                wcs=HSTWCS(hd,("SCI",version))
                if wcs.sip is None or not 0<wcs.idcscale<1:
                    raise ValueError("Incomplete WCS distortion model")
                origin=wcs.pixel_to_world(x,y)
                def offsets(x,y):
                    a,b=origin.spherical_offsets_to(wcs.pixel_to_world(x,y))
                    return np.stack([a.arcsec,b.arcsec],axis=-1)
                dx=offsets(x+.5,y)-offsets(x-.5,y)
                dy=offsets(x,y+.5)-offsets(x,y-.5)
                local=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
                # pamutils reports area divided by IDCSCALE squared.
                pam=pam_from_wcs(wcs)[y,x]*wcs.idcscale**2
                if np.any(local<=0) or np.any(pam<=0):
                    raise ValueError("Nonpositive sample area")
                rel=pam/local
                independent_rows.append(dict(file=row["file"],chip=sci.header["CCDCHIP"],
                    shape=[height,width],referenceScaleArcsec=float(wcs.idcscale),samples=int(x.size),
                    pamVsWcsPercent=summary(100*(rel-1))))
    if len(independent_rows)!=8:
        raise ValueError("Unexpected independent control coverage")

    former=archive/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"
    former_results=json.loads(check(former/"riscontro.json",OLD_RESULT).read_bytes())
    original=check(former/"verifica.py",OLD_HASH).read_text(encoding="utf-8")
    modifications={
        'stamp[name]=dict(meta=meta,':'aligned_header(sci.header)\n            if sci.shape!=(2048,4096):\n                raise ValueError("Static PAM and detector shapes differ")\n            stamp[name]=dict(meta=meta,pam=PAMS[sci.header["CCDCHIP"]].section[index],',
        'input_measure={k:integrate(rate,valid,area,g) for k,g in input_geom.items()}':
        'input_measure={k:integrate(rate,valid,frame["pam"]*nominal_area,g) for k,g in input_geom.items()}',
        'BKL046_N11B_ACS_SAME_APERTURE_AREA_NORMALIZED_V1':'BKL046_N11B_ACS_SAME_APERTURE_STATIC_PAM_V1',
    }
    for old,new in modifications.items():
        if original.count(old)!=1:
            raise ValueError("Frozen experiment no longer matches")
        original=original.replace(old,new,1)
    program=compile(original,str(former/"verifica.py"),"exec")
    with contextlib.ExitStack() as stack:
        pams={chip:stack.enter_context(fits.open(check(assets/f"wfc{chip}_newpam.fits",pin),
                     memmap=True))[0] for chip,pin in PAM_HASHES.items()}
        for p in pams.values():
            if p.shape!=(2048,4096):
                raise ValueError("Official map shape differs")
        sys.argv=[sys.argv[0],str(output),str(runtime),str(drizzle),str(archive)]
        exec(program,{"__name__":"__main__","PAMS":pams,"aligned_header":aligned_header})
    current=json.loads((output/"riscontro.json").read_bytes())
    n11b=[]
    for a,b in zip(former_results["rows"],current["rows"],strict=True):
        keys=("file","band","visit","scale","pixfrac","phase","radius","status",
              "reconstructionAreaNormalizedRate")
        if any(a[k]!=b[k] for k in keys):
            raise ValueError("Comparison changed outside the detector reference")
        if b["status"]!="OK":
            continue
        n11b.append({**{k:a[k] for k in keys[:-2]},
                    "detectorPamVsWcsPercent":100*(b["detectorAreaNormalizedRate"][1]/a["detectorAreaNormalizedRate"][1]-1),
                    "drizzleVsPamPercent":b["changePercent"][1],
                    "changeOfResidualPercentagePoints":b["changePercent"][1]-a["changePercent"][1]})
    if len(n11b)!=152:
        raise ValueError("N11B support changed")
    result=dict(schema="BKL046_ACS_PAM_WCS_COMPARISON_V1",independentWcsGrid=independent_rows,
                n11bSameAperture=n11b,pamSha256=PAM_HASHES,pamutilsWheelSha256=WHEEL_HASH,
                pamutilsSourceSha256=sha256(module_bytes).hexdigest(),
                previousExperimentSha256=OLD_HASH,previousResultSha256=OLD_RESULT,
                independentManifestSha256=INDEPENDENT_PIN,scientificClosures=0,nativeExecutions=0)
    with (output/"confronto.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message=".*invalid escape sequence.*",category=SyntaxWarning)
        main()

