"""Reconcile Gaia DR3 photometric quality diagnostics for the A8 counterparts."""

import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen


ROOT=Path(__file__).resolve().parent
ENDPOINT="https://gea.esac.esa.int/tap-server/tap/sync"
MATCH="2163c0634090a721e8417ccefa52dc7f08534ec44757b96742681a50b102ec7c"
CTE="79707f627f1719f0c2f6ba02cfea573771004ce658da22b64e0ac34f7328da77"
FIELDS=("source_id","phot_g_mean_mag","bp_rp","phot_bp_rp_excess_factor","phot_variable_flag",
        "phot_bp_n_obs","phot_bp_n_blended_transits","phot_bp_n_contaminated_transits",
        "phot_rp_n_obs","phot_rp_n_blended_transits","phot_rp_n_contaminated_transits",
        "has_xp_continuous","has_xp_sampled","has_epoch_photometry","ruwe","ipd_frac_multi_peak")


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def select(sources):
    return ("SELECT "+", ".join(FIELDS)+" FROM gaiadr3.gaia_source WHERE source_id IN ("+
            ",".join(sorted(sources))+") ORDER BY source_id")


def retrieve(adql):
    params={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","MAXREC":"10","QUERY":adql}
    request=Request(ENDPOINT+"?"+urlencode(params),headers={"Accept":"text/csv","User-Agent":"DigitalStarGate GO9433"})
    with urlopen(request,timeout=35) as response:
        raw=response.read(65537)
    if len(raw)>65536:
        raise ValueError("Unexpected Gaia response size")
    return raw


def parse(raw,sources):
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""))
    rows=list(reader)
    if tuple(reader.fieldnames or ())!=FIELDS or len(rows)!=len(sources):
        raise ValueError("Missing or repeated Gaia records")
    result={row["source_id"]:row for row in rows}
    if result.keys()!=sources.keys() or any(None in row or None in row.values() for row in rows):
        raise ValueError("Unexpected Gaia source")
    return result


def fraction(row,band,metric):
    count=row[f"phot_{band}_n_{metric}_transits"]
    total=row[f"phot_{band}_n_obs"]
    if not count.strip() or not total.strip():
        return None
    c,n=int(count),int(total)
    if c<0 or c>n or n<=0:
        raise ValueError("Inconsistent Gaia transit counts")
    return c/n


def main(raw_output,report_output):
    match=ROOT.parent/"BKL046-GO9433-A8-Gaia-20261210/riscontro.json"
    source_rows=json.loads(checked(match,MATCH))["rows"]
    sources={row["uniqueGeometricCandidate"]:row for row in source_rows}
    if len(sources)!=3 or not all(source and source.isdigit() for source in sources):
        raise ValueError("Unexpected Gaia source identities")
    corrected=ROOT.parent/"BKL046-GO9433-A8-CTE-20261210/riscontro-centro-fisso-0.json"
    photo={row["ordinal"]:row for row in json.loads(checked(corrected,CTE))["rows"]}
    adql=select(sources)
    raw=retrieve(adql)
    api=parse(raw,sources)
    comparisons=[]
    for source,match in sources.items():
        row=api[source]
        obs=photo[match["ordinals"][0]]
        first=obs["comparisons"].get("5") or obs["fixedFltCenter"]["apertures"]["5"]
        blend={band:{metric:fraction(row,band,metric) for metric in ("blended","contaminated")}
               for band in ("bp","rp")}
        neighbours=[{"source_id":item["source_id"],"hstEpochSeparationArcsec":item["hstEpochSeparationArcsec"],
                     "deltaG":item["phot_g_mean_mag"]-float(row["phot_g_mean_mag"])}
                    for item in match["candidates"] if item["source_id"]!=source and
                    item["phot_g_mean_mag"] is not None]
        comparisons.append({"ordinals":match["ordinals"],"catalogue":row,"transitFractions":blend,
                            "neighbours":neighbours,"flcToGaiaRatio":first.get("flcToGaiaRatio")})
    report={"schema":"BKL046_GO9433_A8_GAIA_PHOTOMETRIC_QUALITY_V1","endpoint":ENDPOINT,
            "adql":adql,"gaiaCsvSha256":sha256(raw).hexdigest(),"rows":comparisons,
            "epochVariabilityEstablished":False,"catalogueFluxCorrectionEstablished":False,
            "longExposureLinearityValidated":False,"scientificClosures":0}
    with raw_output.open("xb") as file:
        file.write(raw)
    with report_output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in comparisons:
        cat=row["catalogue"]
        print(row["ordinals"],cat["phot_variable_flag"],cat["has_xp_continuous"],cat["has_epoch_photometry"],
              row["transitFractions"],cat["phot_bp_rp_excess_factor"],row["flcToGaiaRatio"])


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
