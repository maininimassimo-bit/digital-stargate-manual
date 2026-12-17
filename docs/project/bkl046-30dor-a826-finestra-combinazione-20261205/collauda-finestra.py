from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root, work, runtime = map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits


def call(script,*args):
    return subprocess.run([sys.executable,"-I","-S","-B",str(script),*map(str,args)],
                          check=True, capture_output=True,text=True)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


prep=root/"BKL046-30Dor-A826-finestra-ESO-nativa-20261204/griglia-fissa/prepare.py"
data=root/"BKL046-30Dor-A826-lettura-finestra-pixtable-20261204/muse_test_dar_check_pixtable.fits"
results={}
with tempfile.TemporaryDirectory(prefix="collaudo-",dir=work) as folder:
    tmp=Path(folder)
    call(prep,data,runtime,tmp)
    source=tmp/"reference.fits"
    original=digest(source)
    bound=[6560.61376953125,6578.11376953125]
    for chunk in (997,16384):
        dest=tmp/f"cut-{chunk}.fits"
        report=tmp/f"report-{chunk}.json"
        call(work/"ritaglia-pixtable.py",runtime,source,original,dest,report,
             "--lower",bound[0],"--upper",bound[1],"--block",chunk,"--celestial-fixture")
        result=json.loads(report.read_bytes())
        with fits.open(dest,memmap=True) as actual, fits.open(tmp/"complete.fits",memmap=True) as expected:
            for got,want in zip(actual[1:],expected[1:],strict=True):
                if (got.header["EXTNAME"] != want.header["EXTNAME"]
                    or got.shape != want.shape or got.data.tobytes() != want.data.tobytes()
                    or got.header.get("BUNIT") != want.header.get("BUNIT")):
                    raise ValueError(f"{got.name} differs from independent fixture")
            for key in ("CRVAL1","CRVAL2","CRPIX1","CRPIX2","EXPTIME","ESO DRS MUSE PIXTABLE WCS"):
                if actual[0].header[key] != expected[0].header[key]:
                    raise ValueError(f"{key} changed")
        results[str(chunk)]=result
    ref,rep=results["997"],results["16384"]
    for field in ("rowIdsSha256","columnsSha256","selectedRows","retainedLimits"):
        if ref[field]!=rep[field]:
            raise ValueError(f"{field} changed with chunk size")
    if digest(source)!=original:
        raise ValueError("Frozen source changed")
    bad=tmp/"should-not-exist.fits"
    invocation=[sys.executable,"-I","-S","-B",str(work/"ritaglia-pixtable.py"),str(runtime),
                str(source),"0"*64,str(bad),str(tmp/"bad.json"),"--lower","6560","--upper","6578"]
    failed=subprocess.run(invocation,capture_output=True,text=True)
    if failed.returncode==0 or bad.exists() or "Frozen input hash mismatch" not in failed.stderr:
        raise ValueError("Altered input claim was not rejected")
    native = tmp/"native.fits"
    first,last = "ESO DRS MUSE PIXTABLE EXP1 FIRST","ESO DRS MUSE PIXTABLE EXP1 LAST"
    with fits.open(source,memmap=False) as image:
        for name in ("xpos","ypos"):
            image[name].data[:] = np.deg2rad(image[name].data)
            image[name].header["BUNIT"]="rad"
        h=image[0].header
        h.remove("ESO DRS MUSE PIXTABLE WCS")
        h[f"HIERARCH {first}"]=0
        h[f"HIERARCH {last}"]=image["lambda"].data.size-1
        image.writeto(native)
    dest=tmp/"native-cut.fits"
    proof=tmp/"native-cut.json"
    call(work/"ritaglia-pixtable.py",runtime,native,digest(native),dest,proof,
         "--lower",bound[0],"--upper",bound[1])
    with fits.open(dest,memmap=False) as actual, fits.open(native,memmap=False) as previous:
        waves=previous["lambda"].data.ravel()
        mask=(waves>=bound[0])&(waves<=bound[1])
        for column in previous[1:]:
            expected=column.data.ravel()[mask]
            if actual[column.name].data.ravel().tobytes()!=expected.tobytes():
                raise ValueError(f"Native column {column.name} differs")
        header=actual[0].header
        origin=actual["origin"].data.astype(np.uint32)
        coords={"X":actual["xpos"].data,"Y":actual["ypos"].data,
                "LAMBDA":actual["lambda"].data,"IFU":(origin>>6)&31,"SLICE":origin&63}
        for label,values in coords.items():
            for side,value in (("LOW",values.min()),("HIGH",values.max())):
                key=f"ESO DRS MUSE PIXTABLE LIMITS {label} {side}"
                if header[key]!=value:
                    raise ValueError(f"Native limit {key} differs")
        if (header[first],header[last])!=(0,ref["selectedRows"]-1):
            raise ValueError("Native exposure row range differs")
    native_result=json.loads(proof.read_bytes())
    wrong=tmp/"wrong-layout.fits"
    result=subprocess.run([sys.executable,"-I","-S","-B",str(work/"ritaglia-pixtable.py"),
                           str(runtime),str(source),original,str(wrong),str(tmp/"wrong.json"),
                           "--lower",str(bound[0]),"--upper",str(bound[1])],
                          capture_output=True,text=True)
    if result.returncode==0 or wrong.exists() or "TAN pixel table in rad" not in result.stderr:
        raise ValueError("Degrees input accepted as native")
with (work/"collaudo-finestra-native.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump({"scope":"AIP measured values with synthetic positioned sky grid",
               "archiveHashMismatchRejected":True,"sevenColumnsMatchIndependentFixture":True,
               "nativeSynthetic":native_result,"degreeLayoutRejectedInNativeMode":True,"results":results},out,sort_keys=True,indent=2)
    out.write("\n")
print(json.dumps({"inputRows":ref["inputRows"],"selectedRows":ref["selectedRows"]}))