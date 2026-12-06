"""Verify the frozen A826 single-pose OH package and optionally the installed Debian runtime."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import re
import subprocess

MODULE="/usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scipost_make_cube.so"
MODULE_SHA="215af17d497f616fd4e16f41a786013327b65d65ef7fe750dcff9214512bf2fc"
LIBRARY="/usr/lib/x86_64-linux-gnu/muse-2.8.7/libmuse.so.43.2.2"
LIBRARY_SHA="0e2e6a2768616cac5e30cef0a31507a05915e56bdaaa88dbb96a1e4be8a67a57"
STAGES=tuple("MUSE.2014-08-19T"+t+"_pst" for t in
             ("09:10:05.503","09:21:26.136","09:32:45.366","09:44:05.439"))
FILES={"reduced-window.fits","output-wcs.fits","window.sof","window-table.json","consegna-finestra.json"}
HASH=re.compile(r"[a-f0-9]{64}")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def options(lower,upper):
    return ["--resample=drizzle","--crtype=median","--crsigma=15","--rc=1.25",
            "--ld=1","--dlambda=1.25","--pixfrac=0.8,0.8","--format=Cube",
            "--lambdamin="+lower,"--lambdamax="+upper]


def verify_package(directory,expected,expected_stage):
    root=directory.resolve(strict=True)
    require(set(p.name for p in root.iterdir())==FILES,"INCOMPLETE_OR_UNEXPECTED_INPUTS")
    for name in FILES:
        path=root/name
        require(path.is_file() and path.resolve()==path,"INPUT_MUST_BE_ORDINARY")
    receipt=(root/"consegna-finestra.json").read_bytes()
    require(sha256(receipt).hexdigest()==expected,"PACKAGE_RECEIPT_DIGEST_DIFFERS")
    record=json.loads(receipt)
    require(record["schema"]=="BKL046_A826_POSE_WINDOW_PACKAGE_V1" and record["recipeExecuted"] is False
            and record["scientificEquivalenceVerified"] is False,"PACKAGE_SCHEMA_OR_STATE_DIFFERS")
    require(type(record["pose"]) is int and 1<=record["pose"]<=4 and
            STAGES[record["pose"]-1]==record["stage"]==expected_stage,"PACKAGE_STAGE_DIFFERS")
    for key in ("archiveReceiptSha256","fullComparisonSha256","fullCubeSha256","reducedTableSha256"):
        require(isinstance(record[key],str) and HASH.fullmatch(record[key]),"PARENT_DIGEST_MISSING")
    for leaf,claimed in [("reduced-window.fits",record["windowTableSha256"]),
                         ("window-table.json",record["windowTableReportSha256"]),
                         ("output-wcs.fits",record["wcs"]["sha256"]),("window.sof",record["sofSha256"])]:
        require(digest(root/leaf)==claimed,f"PACKAGE_MEMBER_DIGEST_DIFFERS {leaf}")
    require((root/"window.sof").read_bytes()==b"reduced-window.fits PIXTABLE_OBJECT\noutput-wcs.fits OUTPUT_WCS\n",
            "PACKAGE_SOF_DIFFERS")
    wcs=record["wcs"]
    lower,upper=wcs["inputWindowAngstrom"]
    band=[Decimal(lower),Decimal(upper)]
    wave=[Decimal(x) for x in wcs["centersAngstrom"]]
    require(len(wave)==11 and all(x.is_finite() for x in wave+band) and
            all(y-x==Decimal("1.25") for x,y in zip(wave,wave[1:])) and
            [wave[0]-Decimal("3.125"),wave[-1]+Decimal("3.125")]==band,"PACKAGE_BAND_DIFFERS")
    crop=json.loads((root/"window-table.json").read_bytes())
    require(crop["coordinateUnit"]=="rad" and crop["selectedRows"]==record["windowTableRows"]>0
            and crop["outputSha256"]==record["windowTableSha256"]
            and crop["inputSha256"]==record["reducedTableSha256"]
            and [float(x) for x in band]==crop["requestedAngstrom"],"PACKAGE_WINDOW_BINDING_DIFFERS")
    require(record["recipe"]=="muse_scipost_make_cube" and record["recipeOptions"]==options(lower,upper),
            "PACKAGE_RECIPE_OPTIONS_DIFFERS")
    return {"packageReceiptSha256":expected,"stage":record["stage"],"recipe":record["recipe"],
            "recipeOptions":record["recipeOptions"],"sourceTableSha256":record["reducedTableSha256"],
            "memberCount":len(FILES),"recipeExecuted":False,"scientificClosure":False}


def verify_runtime():
    plugin=Path(MODULE)
    library=Path(LIBRARY)
    require(digest(plugin)==MODULE_SHA,"INSTALLED_PLUGIN_DIFFERS")
    require(digest(library)==LIBRARY_SHA,"INSTALLED_MUSE_LIBRARY_DIFFERS")
    env={k:v for k,v in os.environ.items() if not k.startswith("LD_")}
    env["LC_ALL"]="C"
    links=subprocess.check_output(["/usr/bin/ldd",str(plugin)],text=True,env=env)
    target=re.findall(r"^\s*libmuse\.so\.43\s+=>\s+(\S+)",links,re.M)
    require(len(target)==1 and Path(target[0]).resolve(strict=True)==library.resolve(strict=True),
            "INSTALLED_LINKED_LIBRARY_DIFFERS")
    fmt="-f="+chr(36)+"{Package}="+chr(36)+"{Version}\n"
    versions=subprocess.check_output(
        ["/usr/bin/dpkg-query","-W",fmt,"esorex","cpl-plugin-muse"],text=True).splitlines()
    require(set(versions)=={"esorex=3.13.6+ds-1","cpl-plugin-muse=2.8.7+dfsg-3"},"INSTALLED_VERSIONS_DIFFER")
    return {"moduleSha256":MODULE_SHA,"museLibrarySha256":LIBRARY_SHA,"packages":sorted(versions),
            "esorexSha256":digest(Path("/usr/bin/esorex"))}


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("receipt_sha256")
    parser.add_argument("stage",choices=STAGES)
    parser.add_argument("output",type=Path)
    parser.add_argument("--installed",action="store_true")
    args=parser.parse_args()
    evidence=verify_package(args.directory,args.receipt_sha256,args.stage)
    evidence["installedRuntime"]=verify_runtime() if args.installed else None
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(evidence,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()