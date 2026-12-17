"""Use catalogue F606W flux as an external check of the unsaturated A8 apertures."""

import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
import math
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen


ROOT=Path(__file__).resolve().parent
PLAN="04337bd15ec1d3590bd1606ae21074fa95b0179e96d996957d6085e7d4d26d5a"
MATCH="2163c0634090a721e8417ccefa52dc7f08534ec44757b96742681a50b102ec7c"
PHOTO="d968a1118948cf8e0f28965f0c579ed6ccecd3c687a81cf05616887f39e2e375"
A8="3fab4b2901177e6072c656d534f8f5c68677e5b102c3823a84739dc80118399f"
ENDPOINT="https://gea.esac.esa.int/tap-server/tap/sync"
AIP="https://gaia.aip.de/tap/sync"
EE={"5":.865,"7":.895,"9":.910}
FIELDS=("source_id","f606w_acswfc_flux","f606w_acswfc_flux_error","f606w_acswfc_mag","f606w_acswfc_flag")


def checked(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def matched_sources():
    path=ROOT.parent/"BKL046-GO9433-A8-Gaia-20261210/riscontro.json"
    rows=json.loads(checked(path,MATCH))["rows"]
    sources={row["uniqueGeometricCandidate"]:row["ordinals"] for row in rows}
    if len(sources)!=3 or not all(source and source.isdigit() for source in sources):
        raise ValueError("Frozen Gaia matches differ")
    return sources


def adql(sources):
    return ("SELECT "+", ".join(FIELDS)+" FROM gaiadr3.synthetic_photometry_gspc WHERE source_id IN ("+
            ",".join(sorted(sources))+") ORDER BY source_id")


def parse_response(raw,sources):
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""))
    rows=list(reader)
    if tuple(reader.fieldnames or ())!=FIELDS or len(rows)>len(sources):
        raise ValueError("Unexpected Gaia response")
    indexed={row["source_id"]:row for row in rows}
    if len(indexed)!=len(rows) or not indexed.keys()<=sources.keys():
        raise ValueError("Unexpected Gaia source")
    return indexed


def query(path,endpoint):
    if endpoint not in (ENDPOINT,AIP):
        raise ValueError("Unknown Gaia archive endpoint")
    sources=matched_sources()
    params={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","MAXREC":"10","QUERY":adql(sources)}
    url=endpoint+"?"+urlencode(params)
    with urlopen(Request(url,headers={"User-Agent":"DigitalStarGate GO9433","Accept":"text/csv"}),
                 timeout=40) as reply:
        raw=reply.read(65537)
    if len(raw)>65536:
        raise ValueError("Unexpected catalogue response length")
    rows=parse_response(raw,sources)
    with path.open("xb") as file:
        file.write(raw)
    with path.with_suffix(".endpoint.json").open("x",encoding="utf-8",newline="\n") as file:
        json.dump({"endpoint":endpoint,"adql":adql(sources),"sha256":sha256(raw).hexdigest()},file,sort_keys=True)
        file.write("\n")
    print(len(rows),"catalogue rows")


def measure(data,csv_file,runtime,output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    sources=matched_sources()
    raw=csv_file.read_bytes()
    receipt=json.loads(csv_file.with_suffix(".endpoint.json").read_bytes())
    if (receipt["endpoint"] not in (ENDPOINT,AIP) or receipt["adql"]!=adql(sources) or
            receipt["sha256"]!=sha256(raw).hexdigest()):
        raise ValueError("Gaia response receipt differs")
    catalogue=parse_response(raw,sources)
    phot=ROOT.parent/"BKL046-GO9433-A8-Fotometria-20261210/riscontro-0.json"
    photo={row["ordinal"]:row for row in json.loads(checked(phot,PHOTO))["rows"]}
    with data.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=A8:
            raise ValueError("Unexpected A8 FITS bytes")
    rows=[]
    with fits.open(data,memmap=False) as image:
        info=image[0].header
        if (info["ROOTNAME"],info["EXPTIME"],info["FILTER1"],info["FILTER2"])!=("j6mfa8v8q",1.0,"F606W","CLEAR2L"):
            raise ValueError("Unexpected HST mode")
        for source,ordinals in sources.items():
            obs=photo[ordinals[0]]
            chip=obs["ccdChip"]
            header,=[image["SCI",ext].header for ext in (1,2) if image["SCI",ext].header["CCDCHIP"]==chip]
            row={"sourceId":source,"ordinals":ordinals,"chip":chip,"filter":"F606W"}
            if source not in catalogue or not catalogue[source]["f606w_acswfc_flux"].strip():
                rows.append({**row,"status":"catalogue-flux-missing"})
                continue
            c=catalogue[source]
            photflam=float(header["PHOTFLAM"])
            predicted=100*float(c["f606w_acswfc_flux"])/photflam
            predicted_sigma=100*float(c["f606w_acswfc_flux_error"])/photflam
            if not all(math.isfinite(x) and x>0 for x in (predicted,predicted_sigma,photflam)):
                raise ValueError("Invalid photometric calibration")
            comparison={}
            for radius,ap in obs["apertures"].items():
                if ap["status"]!="measured":
                    continue
                measured=ap["electrons"]/info["EXPTIME"]
                fraction=EE[radius]
                rate=measured/fraction
                sigma=ap["conditionalSigmaElectrons"]/info["EXPTIME"]/fraction
                ratio=rate/predicted
                comparison[radius]={"encircledEnergy":fraction,"apertureElectronsPerSecond":measured,
                                    "correctedElectronsPerSecond":rate,"conditionalHstSigmaElectronsPerSecond":sigma,
                                    "hstToGaiaRatio":ratio,"conditionalRatioSigma":ratio*math.hypot(
                                        sigma/rate,predicted_sigma/predicted)}
            rows.append({**row,"status":"measured","photflam":photflam,"flcCteApplied":info.get("PCTECORR")=="COMPLETE",
                         "catalogue":c,"gaiaExpectedElectronsPerSecond":predicted,
                         "gaiaSigmaElectronsPerSecond":predicted_sigma,"apertures":comparison})
    report={"schema":"BKL046_GO9433_A8_GAIA_F606W_FLUX_CHECK_V1","protocolSha256":PLAN,"endpoint":receipt["endpoint"],
            "adql":adql(sources),"gaiaCsvSha256":sha256(raw).hexdigest(),"a8Sha256":A8,"rows":rows,
            "longExposureLinearityValidated":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in rows:
        print(row["ordinals"],row["status"],row.get("catalogue",{}).get("f606w_acswfc_flag"),
              {key:value["hstToGaiaRatio"] for key,value in row.get("apertures",{}).items()})


if __name__=="__main__":
    checked(ROOT/"PROTOCOLLO.md",PLAN)
    command,*args=sys.argv[1:]
    if command=="query":
        query(Path(args[0]),args[1] if len(args)==2 else ENDPOINT)
    elif command=="measure":
        measure(*map(Path,args))
    else:
        raise ValueError("Unknown mode")
