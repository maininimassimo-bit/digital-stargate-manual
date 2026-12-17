"""Check the closest UVES slit observations against the target position."""
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import math
import re
import sys

PIN="60933de6837b8297a6fb66c44724dd8da9774ef81df188dd5439dc25c6760d25"
TARGET=(77.168554053375,-68.765457977402)


def header(raw):
    text=unescape(raw.decode("utf-8"))
    fields=dict(re.findall(r"^([A-Z][A-Z0-9 _-]*?)\s*=\s*('[^'\n]*'|[^/\n]+)",text,re.M))
    return {k.strip():v.strip().strip("'").strip() for k,v in fields.items()}


def separation(a,b):
    ra1,dec1=map(math.radians,a)
    ra2,dec2=map(math.radians,b)
    x=math.sin((dec1-dec2)/2)**2+math.cos(dec1)*math.cos(dec2)*math.sin((ra1-ra2)/2)**2
    return math.degrees(2*math.asin(math.sqrt(x)))*3600


def main(directory,out):
    inputs=(directory/"manifest.json").read_bytes()
    assert sha256(inputs).hexdigest()==PIN
    manifests=json.loads(inputs)
    assert len(manifests)==16 and {m["status"] for m in manifests}=={200}
    results=[]
    for row in manifests:
        payload=(directory/"headers"/row["file"]).read_bytes()
        assert len(payload)==row["length"] and sha256(payload).hexdigest()==row["sha256"]
        h=header(payload)
        assert h["ARCFILE"].split(".fits")[0]==row["id"] and h["INSTRUME"]=="UVES"
        assert h["OBJECT"]=="OGLE LMC-SC11 162262" and h["HIERARCH ESO OBS PROG ID"]=="114.272M.001"
        chips=int(h["HIERARCH ESO DET CHIPS"])
        assert chips in (1,2)
        arm="red" if chips==2 else "blue"
        index=3 if arm=="red" else 2
        grating=2 if arm=="red" else 1
        length,width=(float(h[f"HIERARCH ESO INS SLIT{index} {k}"]) for k in ("LEN","WID"))
        assert length>0 and width>0
        assert h["HIERARCH ESO INS SLIT1 NAME"]=="FREE"
        nominal_radius=math.hypot(length/2,width/2)
        distance=separation(TARGET,(float(h["RA"]),float(h["DEC"])))
        results.append(dict(id=row["id"],headerSha256=row["sha256"],arm=arm,
                            centralWavelengthNm=float(h[f"HIERARCH ESO INS GRAT{grating} WLEN"]),
                            slitLengthArcsec=length,slitWidthArcsec=width,
                            sourceToPointingArcsec=distance,slitCircumradiusArcsec=nominal_radius,
                            minimumOutsideCircumcircleArcsec=distance-nominal_radius))
    ranges={}
    for arm in ("blue","red"):
        selected=[r for r in results if r["arm"]==arm]
        assert len(selected)==8
        margins=[r["minimumOutsideCircumcircleArcsec"] for r in selected]
        ranges[arm]=dict(count=len(selected),atLeastOutsideArcsec=min(margins),
                         positiveMarginCount=sum(m>0 for m in margins))
    result=dict(schema="BKL046_NGC1850_UVES_SLIT_RADIAL_EXCLUSION_V1",programme="114.272M.001",
                target="Gaia EDR3 4661271076597871488",inputsSha256=PIN,summary=ranges,
                scope="Nominal slit footprint centred on the recorded raw-header pointing",
                independentSpectrumQualified=False,spectraExtracted=0,frames=results)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(ranges))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
