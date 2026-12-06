"""Prepare an unexecuted OH-window package from a verified A826 full-pose archive."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).parent.parent
CROP=ROOT/"BKL046-30Dor-A826-finestra-combinazione-20261205/ritaglia-pixtable.py"
CROP_SHA="191debad4853902a959cedb161e45a4b701c0a1e5d431ec721c87baF23ecda14".lower()
STAGES=tuple("MUSE.2014-08-19T"+t+"_pst" for t in
             ("09:10:05.503","09:21:26.136","09:32:45.366","09:44:05.439"))
TABLE="PIXTABLE_REDUCED_0001.fits"
CUBE="DATACUBE_FINAL.fits"
RECEIPT="riscontro-scipost.json"
WCS_KEYS=tuple(f"{p}{i}" for p in ("CRPIX","CRVAL","CTYPE","CUNIT") for i in (1,2,3)) + tuple(
    f"CD{i}_{j}" for i in (1,2,3) for j in (1,2,3))
CROSS=("CD1_3","CD2_3","CD3_1","CD3_2")
MARGIN=Decimal("3.125")
HINT=Decimal("6568.74")


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def must(condition,message):
    if not condition:
        raise ValueError(message)


def plain(directory,name):
    f=directory/name
    must(f.is_file() and f.resolve()==f, f"{name}: expected ordinary archive member")
    return f


def archive_inputs(archive,pose,receipt_sha,completion):
    receipt=plain(archive,RECEIPT)
    data=receipt.read_bytes()
    must(sha256(data).hexdigest()==receipt_sha,"Archive receipt fingerprint differs")
    r=json.loads(data)
    must(r["stage"]==STAGES[pose-1] and r["archiveContentVerified"] is True
         and r["verifiedInputIfus"]==24 and r["counterDelta"]["oom_kill"]==0,
         "Archive stage or verified input coverage differs")
    must(completion["stage"]==r["stage"] and completion["archiveReceiptSha256"]==receipt_sha
         and completion["candidateSha256"]==r["products"][CUBE]["sha256"],"Full-cube comparison binding differs")
    for name in (CUBE,TABLE):
        path=plain(archive,name)
        entry=r["products"][name]
        must(re.fullmatch(r"[a-f0-9]{64}",entry["sha256"]) and entry["bytes"]==path.stat().st_size,
             f"{name}: invalid archive identity")
    must(digest(archive/CUBE)==r["products"][CUBE]["sha256"],"Full FITS fingerprint differs")
    return r


def build_wcs(full,expected_shape,out,np,fits,WCS):
    with fits.open(full,memmap=True) as hdus:
        data,stat=(hdus[key] for key in ("DATA","STAT"))
        shape=list(data.shape)
        must(shape==list(stat.shape)==expected_shape and shape[0]>11,"Full cube geometry differs")
        must(all(data.header.count(k)==stat.header.count(k)==1
                 and data.header[k]==stat.header[k] for k in WCS_KEYS),"DATA and STAT WCS differ")
        wh={key:data.header[key] for key in WCS_KEYS}
        must(wh["CTYPE3"]=="AWAV" and wh["CUNIT3"]=="Angstrom" and wh["CD3_3"]==1.25
             and all(wh[k]==0 for k in CROSS),"Expected the A826 separable air-wavelength grid")
        coordinate=lambda key:Decimal(str(wh[key]))
        centers=[coordinate("CRVAL3")+(i+1-coordinate("CRPIX3"))*coordinate("CD3_3")
                 for i in range(shape[0])]
        center=min(range(shape[0]),key=lambda i:abs(centers[i]-HINT))
        must(abs(centers[center]-HINT)<Decimal("0.625")
             and 0<center-5<=center+5<shape[0]-1,"OH line has no unique interior 11-plane window")
        window=centers[center-5:center+6]
        wh["CRPIX3"]=6.0
        wh["CRVAL3"]=float(centers[center])
        fits.PrimaryHDU(np.zeros((11,*shape[1:]),dtype=np.uint8),header=fits.Header(wh)).writeto(out,checksum=True)
        a=WCS(data.header)
    with fits.open(out,memmap=True,checksum=True) as b:
        h=b[0]
        must(h.verify_checksum()==1 and list(h.shape)==[11,*shape[1:]],"WCS output reread differs")
        must(all(h.header[k]==v for k,v in wh.items()),"Written WCS keyword differs")
        x,y,z=np.meshgrid([0,shape[2]//2,shape[2]-1],
                          [0,shape[1]//2,shape[1]-1],np.arange(11))
        reference=a.pixel_to_world_values(x,y,z+center-5)
        observed=WCS(h.header).pixel_to_world_values(x,y,z)
        delta=[float(np.max(np.abs(i-j))) for i,j in zip(reference,observed,strict=True)]
        must(all(d<=t for d,t in zip(delta,(1e-12,1e-12,1e-18),strict=True)),"World coordinates changed on write")
    return {"selectedFullZeroBasedPlanes":list(range(center-5,center+6)),
            "coreZeroBasedPlanes":list(range(center-2,center+3)),"centersAngstrom":[str(v) for v in window],
            "inputWindowAngstrom":[str(window[0]-MARGIN),str(window[-1]+MARGIN)],
            "commonWcsShapeZYX":[11,*shape[1:]],"verifiedWorldCoordinateCount":int(x.size),
            "maxWorldDeltaDegDegMetre":delta,"sha256":digest(out)}


def prepare(runtime, archive, pose, receipt_sha, completion_path, completion_sha, dest):
    must(1<=pose<=len(STAGES) and not dest.exists(),"Use a known pose and new destination")
    raw=completion_path.read_bytes()
    must(sha256(raw).hexdigest()==completion_sha,"Full comparison receipt fingerprint differs")
    verified=json.loads(raw)
    verified["stage"]=verified["raw"]+"_pst"
    record=archive_inputs(archive.resolve(strict=True),pose,receipt_sha,verified)
    must(digest(CROP)==CROP_SHA,"Frozen native table cutter fingerprint differs")
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS
    with tempfile.TemporaryDirectory(prefix=dest.name+"-staging-",dir=dest.parent) as tmp:
        stage=Path(tmp)/"candidate"
        stage.mkdir()
        geom=build_wcs(archive/CUBE,record["products"][CUBE]["shapeZYX"],stage/"output-wcs.fits",np,fits,WCS)
        source=record["products"][TABLE]["sha256"]
        args=[str(sys.executable),"-I","-S","-B",str(CROP),str(runtime),str(archive/TABLE),source,
              str(stage/"reduced-window.fits"),str(stage/"window-table.json"),
              "--lower",geom["inputWindowAngstrom"][0],"--upper",geom["inputWindowAngstrom"][1]]
        proc=subprocess.run(args,capture_output=True,text=True)
        if proc.returncode:
            raise ValueError(f"Native table cut rejected: {proc.stderr.strip()}")
        window=json.loads((stage/"window-table.json").read_bytes())
        must(window["inputSha256"]==source and window["coordinateUnit"]=="rad"
             and window["outputSha256"]==digest(stage/"reduced-window.fits"),"Cut table receipt differs")
        sof="reduced-window.fits PIXTABLE_OBJECT\noutput-wcs.fits OUTPUT_WCS\n"
        (stage/"window.sof").write_bytes(sof.encode("ascii"))
        options=["--resample=drizzle","--crtype=median","--crsigma=15","--rc=1.25",
                 "--ld=1","--dlambda=1.25","--pixfrac=0.8,0.8","--format=sdpCube",
                 "--lambdamin="+geom["inputWindowAngstrom"][0],"--lambdamax="+geom["inputWindowAngstrom"][1]]
        result={"schema":"BKL046_A826_POSE_WINDOW_PACKAGE_V1","pose":pose,"stage":record["stage"],
                "fullComparisonSha256":completion_sha,"archiveReceiptSha256":receipt_sha,
                "fullCubeSha256":record["products"][CUBE]["sha256"],"reducedTableSha256":source,
                "frozenCutScriptSha256":CROP_SHA,"windowTableSha256":window["outputSha256"],
                "windowTableReportSha256":digest(stage/"window-table.json"),"windowTableRows":window["selectedRows"],
                "wcs":geom,"sofSha256":sha256(sof.encode("ascii")).hexdigest(),
                "recipe":"muse_scipost_make_cube","recipeOptions":options,
                "recipeExecuted":False,"scientificEquivalenceVerified":False}
        with (stage/"consegna-finestra.json").open("x",encoding="utf-8",newline="\n") as out:
            json.dump(result,out,indent=2,allow_nan=False)
            out.write("\n")
        stage.rename(dest)
        return result


def main():
    parser=ArgumentParser(description=__doc__)
    for name in ("runtime","archive","comparison","destination"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--pose",required=True,type=int,choices=(1,2,3,4))
    parser.add_argument("--archive-sha256",required=True)
    parser.add_argument("--comparison-sha256",required=True)
    cli=parser.parse_args()
    prepare(cli.runtime,cli.archive,cli.pose,cli.archive_sha256,cli.comparison,cli.comparison_sha256,cli.destination)


if __name__=="__main__":
    main()