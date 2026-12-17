"""Recompute the complete NGC288 offline benchmark from its exported FITS."""
import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

PACK = "39e9e90ce5569d5a791d2f6d6eb81d309d9d5e019296b3eaf75c406ef29090a7"
INPUTS = {
    "verifica.py":"63dae9108be8f1a7bc81623b1f4602fe678a504275042e222c84832ebb867717",
    "fotometria.json":"cb004d4367b4ccc61fda72f07fe02cd498c08f50835fb7cc9afe48b3d2a2f00c",
}
VARIANTS = {"original":"archived-dq","replay":"replay-dq","without4096":"clear4096-dq"}

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive","originals","runtime","output"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    if digest(args.archive)!=PACK or any(digest(args.originals/p)!=s for p,s in INPUTS.items()):
        raise ValueError("Frozen case archive or reference differs")
    sys.path.insert(0,str(args.runtime))
    from astropy.io import fits
    legacy=runpy.run_path(str(args.originals/"verifica.py"))
    totals={}
    with ZipFile(args.archive) as z:
        manifest=json.loads(z.read("manifest.json"))
        contents=manifest["sha256"]
        if len(set(z.namelist()))!=385 or len(z.namelist())!=385 or set(z.namelist())!=set(contents)|{"manifest.json"}:
            raise ValueError("Member roster differs")
        if any(sha256(z.read(name)).hexdigest()!=expected for name,expected in contents.items()):
            raise ValueError("Archived plane was altered")
        cfg=manifest["apertureProtocol"]
        truth=legacy["references"](cfg)
        seen=set()
        totals={name:Counter() for name in VARIANTS}
        max_delta=0.0
        for case in manifest["cases"]:
            item=case["exposure"],case["sourceId"]
            if item in seen:
                raise ValueError("Duplicate case")
            seen.add(item)
            x0,y0=case["detectorX0Y0"]
            local=case["stampProjectedXY"]
            if len(local)!=2 or [round(v) for v in local]!=[cfg["stampRadius"]]*2:
                raise ValueError(f"{item}: local origin differs")
            with ExitStack() as stack:
                def plane(label):
                    h=stack.enter_context(fits.open(BytesIO(z.read(case["planes"][label]))))[0]
                    if (h.shape!=(61,61) or h.header["ROOTNAME"]!=item[0] or
                        h.header["CCDCHIP"]!=case["chip"] or h.header["EXPTIME"]!=130 or
                        [h.header["DET_X0"],h.header["DET_Y0"]]!=[x0,y0]):
                        raise ValueError(f"{item}/{label}: plane geometry differs")
                    return h
                sci,pam,err=plane("sci"),plane("pam"),plane("err")
                if sci.header["BUNIT"]!="ELECTRONS" or err.header["BUNIT"]!="ELECTRONS" or pam.header["BUNIT"]!="UNITLESS":
                    raise ValueError(f"{item}: plane units differ")
                for name,label in VARIANTS.items():
                    prior=case["previousOfflineOutcomes"][name]
                    quality=plane(label)
                    if quality.header["BITPIX"]!=32 or quality.header["BUNIT"]!="BITMASK":
                        raise ValueError(f"{item}/{name}: DQ is not the expected integer plane")
                    outcome=legacy["measure"](sci,quality,pam.data,local,prior["nearestBrightNeighborPx"],truth[item[1]],cfg)
                    outcome["centerXY"]=[outcome["centerXY"][0]+x0,outcome["centerXY"][1]+y0]
                    outcome["projectedXY"]=case["detectorProjectedXY"]
                    if outcome!=prior:
                        raise ValueError(f"{item}/{name}: archived outcome differs")
                    totals[name][outcome["status"]]+=1
                    if outcome.get("withinFivePctBothBackgrounds"):
                        totals[name]["withinFivePct"]+=1
                    for observed,expected in zip(outcome.get("measurements",[]),prior.get("measurements",[]),strict=True):
                        max_delta=max(max_delta,abs(observed["rate"]-expected["rate"]))
        if len(seen)!=64:
            raise ValueError("Frozen case census differs")
    result={"schema":"BKL046_NGC288_EXPORTED_FITS_OFFLINE_REPLAY_V1","archiveSha256":PACK,
            "verifiedMembers":385,"cases":len(seen),"exactVariantOutcomes":len(seen)*len(VARIANTS),
            "maxRateDelta":max_delta,"outcomes":totals,"pixInsightExecuted":False,"scientificClosure":False}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    main()
