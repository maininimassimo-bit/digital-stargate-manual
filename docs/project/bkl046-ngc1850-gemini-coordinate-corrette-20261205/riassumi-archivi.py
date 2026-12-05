"""Classify SALT and GMOS public archive hits without assuming slit coverage."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root, runtime, output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.coordinates import SkyCoord

ra,dec=77.168554053,-68.765457977
target=SkyCoord(ra,dec,unit="deg",frame="icrs")
def finite_band(row):
    pair=[row.get("energy.min_wavelength"),row.get("energy.max_wavelength")]
    return [float(v)*1e10 for v in pair] if all(pair) else None

def salt(name):
    raw=(root/(name+".response")).read_bytes()
    receipt=json.loads((root/"salt-accessi.json").read_bytes())[name]
    if receipt["status"]!=200 or sha256(raw).hexdigest()!=receipt["sha256"]:
        raise ValueError(f"{name}: public metadata changed")
    result=json.loads(raw)["data"]["dataFiles"]
    rows=result["dataFiles"]
    if not 0<len(rows)<250 or len(rows)!=result["pageInfo"]["itemsTotal"]:
        raise ValueError(f"{name}: vocabulary test or coverage truncated")
    return [{entry["name"]:entry["value"] for entry in row["metadata"]}|{"id":row["id"]} for row in rows]

salt_rows=salt("ngc1850-salt")
control=salt("ngc104-control-salt")
kinds=Counter((r["target.name"],r["instrument.name"],r["instrument_mode.instrument_mode"]) for r in salt_rows)
cluster=[r for r in salt_rows if r["target.name"]=="NGC 1850 Dark Moon"]
band=[finite_band(r) for r in cluster]
if not cluster or any(b is None for b in band):
    raise ValueError("SALT cluster wavelength metadata incomplete")
cluster_band=[min(b[0] for b in band),max(b[1] for b in band)]
neighbors=[]
for row in salt_rows:
    if row["instrument_mode.instrument_mode"]!="Spectroscopy":
        continue
    separation=target.separation(SkyCoord(float(row["position.ra"]),float(row["position.dec"]),unit="deg")).arcsec
    neighbors.append({"id":row["id"],"target":row["target.name"],"observation":row["observation_group.observation_group_id"],
                      "pointingOffsetArcsec":float(separation),"bandAngstrom":finite_band(row)})
neighbors.sort(key=lambda item:(item["pointingOffsetArcsec"],item["id"]))
preview=json.loads((root/"salt-header-accessi.json").read_bytes())
if set(preview)!={row["id"] for row in neighbors}:
    raise ValueError("SALT header attempts do not match the conventional RSS results")

raw=(root/"centres-box-async.vot").read_bytes()
digest=sha256(raw).hexdigest()
if digest!="f3784d4f8bbb20b59fe04ce7d277e1dc535acbfe76ddfff6e95887e777048d8a":
    raise ValueError("CADC snapshot changed")
xml=ET.fromstring(raw)
flags=[v.get("value") for v in xml.findall(".//{*}INFO") if v.get("name")=="QUERY_STATUS"]
if flags!=["OK"]:
    raise ValueError("CADC query response was not a complete successful result")
table=xml.find(".//{*}TABLE")
fields=[entry.attrib["name"] for entry in table.findall("{*}FIELD")]
gemini=[dict(zip(fields,[x.text for x in row],strict=True)) for row in table.findall(".//{*}TR")]
grouped=defaultdict(list)
for row in gemini:
    if (row["instrument_name"],row["dataproduct_type"])==("GMOS-S","spectrum"):
        grouped[row["obs_id"].rsplit("-",1)[0]].append(row)
regions=sum(bool(row["s_region"]) for rows in grouped.values() for row in rows)
report={
    "schema":"BKL046_NGC1850_INDEPENDENT_ARCHIVE_SALT_AND_GEMINI_V1",
    "target":{"gaiaSource":"4661271076597871488","icrs":[ra,dec]},
    "salt":{"publicTargetConeRadiusArcmin":7,"rows":len(salt_rows),"positiveControlRows":len(control),
            "groups":[{"target":k[0],"instrument":k[1],"mode":k[2],"count":v} for k,v in sorted(kinds.items())],
            "clusterRows":len(cluster),"clusterBandEnvelopeAngstrom":cluster_band,
            "clusterHalphaInReportedBands":any(a<=6562.8<=b for a,b in band),
            "neighboringSpectra":neighbors,"neighboringHeadersAvailable":sum(v["headerPresent"] for v in preview.values())},
    "geminiCadc":{"rows":len(gemini),"reportedGmosSpectralDatasets":sum(map(len,grouped.values())),
                  "datasetsWithInstrumentEnvelope":regions,"snapshotSha256":digest,
                  "groups":[{"observation":key,"datasets":len(rows),
                             "reportedMinimumAngstrom":min(float(r["em_min"])*1e10 for r in rows),
                             "reportedMaximumAngstrom":max(float(r["em_max"])*1e10 for r in rows),
                             "firstObservationDataset":min(r["obs_id"] for r in rows)}
                            for key,rows in sorted(grouped.items())]},
    "actualSlitCoverageVerified":False,"independentRedSpectrumOfTargetVerified":False,
}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")