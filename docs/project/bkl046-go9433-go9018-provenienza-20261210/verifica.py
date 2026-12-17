"""Reconcile exposure time against MAST metadata, FITS headers and CALACS trailers."""

from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys


ROOT=Path(__file__).resolve().parent
SUBJECTS={"j8c002o6q":("j8c002050","4256927d0ad5f75765d16abeb65ccb22527580290b4fe3a3e8064f6cfaed14bb"),
          "j8c002o7q":("j8c002050","b0e07450b50fedb298ec6c01cc9d74f9f489a9723c81ab857bb30de65b195f7c"),
          "j8c012pnq":("j8c012050","58128a0b1ab6f46fcc69952cbdae3df6a5d800a27d5db876863c217fa11055ac"),
          "j8c012poq":("j8c012050","2628747db49c2724d60e4a55c4ec27ad3b41157a8618c0f1f12089bdd20f5f18")}
FLT_PINS="7739adb52b50e127a05b040dd2caa40b2cf784a00ae664e9e0b5d2bb19690b02"


def verify(path,expected):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=expected:
            raise ValueError(f"{path.name} differs")


def trailer_time(lines,header):
    numbers=r"([0-9]+(?:\.[0-9]+)?)"
    values=[]
    for label in (r"Downtime = "+numbers,r"Planned Integration time = "+numbers+r", Exposure time = "+numbers):
        hits=re.findall(r"GCJ_exptime: "+label,"\n".join(lines))
        if len(hits)!=1:
            raise ValueError("Missing or repeated timing record")
        values.append(hits[0])
    downtime,planned,integrated=map(float,(values[0],*values[1]))
    if downtime<=planned or integrated!=0:
        raise ValueError("Timing and header do not agree")
    if header["EXPTIME"]!=0 or header["EXPFLAG"]!="EXCESSIVE DOWNTIME":
        raise ValueError("Unexpected zero-exposure classification")
    return {"plannedSeconds":planned,"downtimeSeconds":downtime,"integratedSeconds":integrated}


def main(inputs,runtime,output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    upstream=ROOT.parent/"BKL046-GO9433-Pose-Brevi-Indipendenti-20261210"
    verify(upstream/"impronte.json",FLT_PINS)
    flt_pins=json.loads((upstream/"impronte.json").read_bytes())
    sky_raw=(upstream/"sky-center-response.json").read_bytes()
    products_raw=(upstream/"products-response.json").read_bytes()
    associations={row["obs_id"]:row for row in json.loads(sky_raw)["data"] if row["obs_id"] in
                  {subject[0] for subject in SUBJECTS.values()}}
    products={row["productFilename"]:row for row in json.loads(products_raw)["data"]}
    rows=[]
    for exposure,(assoc,trail_pin) in SUBJECTS.items():
        leaf=exposure+"_flt.fits"
        trail=exposure+"_trl.fits"
        for path,expected in ((inputs/leaf,flt_pins[leaf]),(ROOT/trail,trail_pin)):
            verify(path,expected)
            if products[path.name]["size"]!=path.stat().st_size:
                raise ValueError("MAST product size differs")
        h=fits.getheader(inputs/leaf)
        if (h["ROOTNAME"],h["PROPOSID"],h["ASN_ID"].lower(),h["TARGNAME"])!=(exposure,9018,assoc,"NGC104"):
            raise ValueError("Conflicting association")
        with fits.open(ROOT/trail,memmap=False) as file:
            lines=[row[0].strip() for row in file[1].data]
        timed=trailer_time(lines,h) if h["EXPTIME"]==0 else None
        if timed is None and (h["EXPTIME"]!=5 or h["EXPFLAG"]!="NORMAL" or
                              any("EXPFLAG  set to EXCESSIVE DOWNTIME" in line for line in lines)):
            raise ValueError("Unexpected five-second header status")
        rows.append({"root":exposure,"association":assoc,"associationMetadataSeconds":associations[assoc]["t_exptime"],
                     "associationTitle":associations[assoc]["obs_title"],"fitsSeconds":h["EXPTIME"],
                     "fitsExpFlag":h["EXPFLAG"],"elapsedStartToEndSeconds":(h["EXPEND"]-h["EXPSTART"])*86400,
                     "fitsDarkSeconds":h["DARKTIME"],"trlTime":timed,"fitsSha256":flt_pins[leaf],
                     "trailerSha256":trail_pin,"photometricReferenceQualified":False})
    report={"schema":"BKL046_GO9018_MEMBER_TIMING_PROVENANCE_V1","rows":rows,"scientificClosures":0,
            "mastMetadataSha256":sha256(sky_raw).hexdigest(),"productsSha256":sha256(products_raw).hexdigest(),
            "causeOfFiveSecondRegistrationFailureVerified":False}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["root"],row["fitsSeconds"],row["fitsExpFlag"],row["trlTime"])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
