"""Verify archived HST guidance records against the FLT exposure identities."""

from datetime import datetime
from hashlib import file_digest,sha256
import json
import math
from pathlib import Path
import sys


ROOT=Path(__file__).resolve().parent
RECORDS = {
    "j8c002050": ("dbf95b7ad385f4396b10f0c2f9eeb6e5b5ce4c3c5397b2f5d3d08fda07d05616",
                  "56e795c63fc2e8914bc994d83d5c9c111c99131265f8869f43d59ae49be77899",
                  ("j8c002o6q","j8c002o7q")),
    "j8c012050": ("6db6484d5d1e9dd10726efbef7d162bd4ec2458b771f00140283c34bdf0a01c0",
                  "c247d189015e61da58fd2144eeb81658ed122df9b5540b4ac47d7b68e2181ee8",
                  ("j8c012pnq","j8c012poq")),
    "j9dw06xoj": ("a0569252ee63b188add42aba5a5c3b2f5f61b7c1ad2275509db86f05168f8938",
                  "ab82abc0dabeaec3c404b00fb128faec3802c4d65193a49ead10ff30d2797ca1",
                  ("j9dw06xoq",)),
}
FLT_PINS="7739adb52b50e127a05b040dd2caa40b2cf784a00ae664e9e0b5d2bb19690b02"


def verify(path,expected):
    with path.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=expected:
            raise ValueError(f"{path.name} differs")


def finite_column(table,key,limit):
    return [float(v) for v in table[key] if math.isfinite(float(v)) and abs(float(v))<limit]


def read_member(header,table,science):
    if header["EXPNAME"].lower()!=table.header["EXPNAME"].lower():
        raise ValueError("JIF and JIT identities differ")
    values=table.data
    valid_jitter=[len(finite_column(values,f"SI_V{axis}_AVG",1e6)) for axis in (2,3)]
    times=finite_column(values,"Seconds",1e6)
    if len(times)!=len(values) or any(t<0 for t in times):
        raise ValueError("Invalid JIT elapsed seconds")
    jif_end=datetime.strptime(header["ENDTIME"],"%Y.%j:%H:%M:%S")
    science_begin=datetime.fromisoformat(science["DATE-OBS"]+"T"+science["TIME-OBS"])
    return {"telemetryExposure":header["EXPNAME"].lower(),"scienceExposure":science["ROOTNAME"],
            "scienceHeaderFgsLock":science["FGSLOCK"],"scienceHeaderExpFlag":science["EXPFLAG"],
            "secondsIntegratedInScienceHeader":science["EXPTIME"],
            "telemetryGuideMode":header["GUIDEACT"],"guideStarFailure":header.get("GSFAIL"),
            "takeDataDownReported":bool(header.get("TDF-DOWN",False)),
            "slewingReported":bool(header.get("SLEWING",False)),
            "telemetryRows":len(times),"takeDataRows":int(sum(v==1 for v in values["TakeData"])),
            "jitterAverageValidSamplesV2V3":valid_jitter,
            "jifJitterRmsMasV2V3":[value if value>=0 else None for value in (header["V2_RMS"],header["V3_RMS"])],
            "telemetryWindowStarts":header["STARTIME"],"telemetryWindowEnds":header["ENDTIME"],
            "scienceHeaderTimeObs":science_begin.isoformat(),
            "scienceHeaderTimeMinusTelemetryEndSeconds":(science_begin-jif_end).total_seconds()}


def main(inputs,runtime,output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    upstream=ROOT.parent/"BKL046-GO9433-Pose-Brevi-Indipendenti-20261210"
    verify(upstream/"impronte.json",FLT_PINS)
    science_pins=json.loads((upstream/"impronte.json").read_bytes())
    products_raw=(upstream/"products-response.json").read_bytes()
    products={row["productFilename"]:row for row in json.loads(products_raw)["data"]}
    observations=[]
    for association,(jif_pin,jit_pin,members) in RECORDS.items():
        jif,jit=(ROOT/f"{association}_{suffix}.fits" for suffix in ("jif","jit"))
        for path,expected in ((jif,jif_pin),(jit,jit_pin)):
            verify(path,expected)
            if products[path.name]["size"]!=path.stat().st_size:
                raise ValueError("MAST product size differs")
        with fits.open(jif,memmap=False) as image,fits.open(jit,memmap=False) as table:
            if image[0].header["ROOTNAME"]!=association or table[0].header["ROOTNAME"]!=association:
                raise ValueError("Jitter product identity differs")
            headers={h.header["EXPNAME"].lower():h.header for h in image[1:]}
            tables={h.header["EXPNAME"].lower():h for h in table[1:]}
            expected={name[:-1]+"j" for name in members}
            if headers.keys()!=tables.keys() or headers.keys()!=expected:
                raise ValueError("Jitter member list differs")
            rows=[]
            for name in members:
                leaf=name+"_flt.fits"
                verify(inputs/leaf,science_pins[leaf])
                science=fits.getheader(inputs/leaf)
                if science["ROOTNAME"]!=name:
                    raise ValueError("FLT identity differs")
                key=name[:-1]+"j"
                rows.append(read_member(headers[key],tables[key],science))
            summary=image[0].header
            observations.append({"association":association,"commandedGuideMode":summary["GUIDECMD"],
                                 "associationGuideStarFailure":summary["T_GSFAIL"],
                                 "associationTakeDataDown":summary["T_TDFDWN"],
                                 "jifSha256":jif_pin,"jitSha256":jit_pin,"members":rows})
    report={"schema":"BKL046_GO9018_GUIDANCE_TELEMETRY_V1","productsSha256":sha256(products_raw).hexdigest(),
            "observations":observations,"absoluteSkyAlignmentVerified":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for obs in observations:
        for row in obs["members"]:
            print(row["scienceExposure"],row["telemetryGuideMode"],row["guideStarFailure"],
                  row["takeDataRows"],row["telemetryRows"],row["jifJitterRmsMasV2V3"])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
