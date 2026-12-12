from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Different source {path.name}")
    return value


def main():
    directory, runtime, archive = map(Path, sys.argv[1:])
    images = archive / "BKL046-30Dor-WFPC2-FITS-20261203"
    baseline = archive / "BKL046-30Dor-MUSE-righe-passabande-20261203"
    decam = archive / "BKL046-30Dor-passabande-N662-F656N-20261203"
    muse = archive / "BKL046-30Dor-MUSE-cubo-ESO-20261203"
    wfc = archive / "BKL046-F656N-30Dor-visite-riservate-v708"
    reference = baseline / "verifica.py"
    source = pinned(reference,"9445f943d93ac81a087a22e800be4c886b98bdb5b41c0a9070f8a64c6943601a").decode()
    front, stop, _ = source.partition("\nspace={}")
    if not stop:
        raise ValueError("Missing prior spectral model entry")
    ns={"__file__":str(reference)}
    original = sys.argv
    try:
        sys.argv = [str(reference),str(runtime),str(baseline),str(decam),str(muse),str(wfc),str(directory/"unused.json")]
        exec(compile(front,str(reference),"exec"),ns)
    finally:
        sys.argv = original
    pc_profiles = {
       "PC1":("WFPC2-PC.F656N","a526e3871b53f71b1ba35570da25a2d3f9d2dd287b67a86ea97c7e21a9c7cf72"),
       "WF4":("WFPC2-WF.F656N","f2e19516b25d63055ba213d28b370bda137dd680de0e5349faaf4de12facc825"),
    }
    curves = {}
    for detector,(profile,digest) in pc_profiles.items():
        doc=ET.fromstring(pinned(directory/(profile+".raw"),digest))
        meta={x.get("name"):x.get("value") for x in doc.findall(".//{*}PARAM")}
        if meta["filterID"]!="HST/"+profile or meta["components"]!="Filter + CCD + Instrument":
            raise ValueError(f"Unexpected profile definition for {detector}")
        curves[detector]=ns["table"]([tuple(float(v.text) for v in row) for row in doc.findall(".//{*}TR")])
    obs = [
      ("u5bd0305r",images/"u5bd0305r_flt.fits", "80bdf749e253ff1904673eb61703846732eab4f63adb36de111820beeb3beebe"),
      ("u5bd0306m",images/"u5bd0306m_flt.fits", "e66a40e626dd65d735f3d666917e81bfdb889b61cd995fda16c97819680120c2"),
    ]
    ephemeris={}
    for name,file,digest in obs:
        pinned(file,digest)
        hdr=ns["getheader"](file)
        when=ns["Time"]((hdr["EXPSTART"]+hdr["EXPEND"])/2,format="mjd",scale="utc")
        ephemeris[name]=ns["get_body_barycentric_posvel"]("earth",when,ephemeris="builtin")[1].xyz.to_value(ns["u"].km/ns["u"].s)
    Time,unit=ns["Time"],ns["u"]
    for row in json.loads((wfc/"ingressi.json").read_bytes()):
        h=ns["getheader"](wfc/row["file"])
        if (h["INSTRUME"],h["PROPOSID"],h["FILTER"],h["ROOTNAME"].lower())!=("WFC3",11360,"F656N",row["root"]):
            raise ValueError("Unexpected WFC3 observation")
        when=Time((h["EXPSTART"]+h["EXPEND"])/2,format="mjd",scale="utc")
        ephemeris[row["root"]]=ns["get_body_barycentric_posvel"]("earth",when,ephemeris="builtin")[1].xyz.to_value(unit.km/unit.s)
    rows=[]
    excluded=[]
    for patch in ns["report"]["rows"]:
        fit=patch["fits"]
        if any(f["status"]!="MEASURED" for f in fit.values()):
            excluded.append(dict(pixel=patch["musePixel"],status={k:v["status"] for k,v in fit.items()}))
            continue
        sky=ns["SkyCoord"](ra=patch["ra"]*unit.deg,dec=patch["dec"]*unit.deg).cartesian.xyz.value
        los={key:float(ns["np"].dot(value,sky)) for key,value in ephemeris.items()}
        for (detector,curve), (pc,_,_), (wfc_name,vector) in product(curves.items(),obs,ephemeris.items()):
            if wfc_name.startswith("u5"):
                continue
            def factor(c, key, orbital, width):
                return ns["mixture"](fit,ns["line_factors"](c,fit,ns["rest_vacuum"],los[key]+orbital,width))
            pc_nominal=factor(curve,pc,0,0)
            wfc_nominal=factor(ns["hst_curve"],wfc_name,0,0)
            ranges=[100*(factor(curve,pc,a,width)/factor(ns["hst_curve"],wfc_name,b,width)-1)
                    for a,b,width in product((-8,0,8),(-8,0,8),(0,1.3))]
            rows.append(dict(pixel=patch["musePixel"],wfpc=pc,wfc3=wfc_name,profile=detector,
                             wfpcNiiPercent=100*(pc_nominal-1),wfc3NiiPercent=100*(wfc_nominal-1),
                             differentialPercent=100*(pc_nominal/wfc_nominal-1),
                             minDifferentialPercent=min(ranges),maxDifferentialPercent=max(ranges)))
    assert len(rows)==80
    result=dict(schema="BKL046_30DOR_WFPC2_WFC3_NII_RESPONSE_V1",rows=rows,excluded=excluded,
                stsynphotNominalProfiles={k:{"id":"HST/"+v[0],"sha256":v[1]} for k,v in pc_profiles.items()},
                hstOrbitalScenarioKmS=[-8,0,8],lineSigmaAngstrom=[0,1.3],
                chipSpecificResponseForSciencePixelsQualified=False,nativeExecutions=0)
    with (directory/"confronto.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    for subset in (rows,):
        print(len(subset), min(r["differentialPercent"] for r in subset),max(r["differentialPercent"] for r in subset),
              min(r["minDifferentialPercent"] for r in subset),max(r["maxDifferentialPercent"] for r in subset))


if __name__=="__main__":
    main()
