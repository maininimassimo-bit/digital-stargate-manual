import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io.votable import parse_single_table

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def verified(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Pin differs: {path}")
    return data

def check(condition, msg):
    if not condition:
        raise ValueError(msg)

pins = json.loads((ROOT / "acquisizione.json").read_text(encoding="utf-8-sig"))
plan = json.loads(verified(ROOT/"protocollo.json", "30e4032ebe2c46b51abbffd89a0b28f021b317efdcac8c609a527103227b34c6"))
source = json.loads(verified(Path("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json"), plan["gaiaSha256"]))

def table(name):
    query, data = [verified(ROOT / namefile, pins[namefile]) for namefile in (name+".adql", name+".vot")]
    check(b"<!DOCTYPE" not in data, "Unexpected XML doctype")
    infos = [e for e in ET.fromstring(data).iter() if e.tag.rsplit("}",1)[-1] == "INFO"]
    check([e.get("value") for e in infos if e.get("name") == "QUERY_STATUS"] == ["OK"], name)
    check([e.get("value") for e in infos if e.get("name") == "QUERY"] == [query.decode()], name + " query echo")
    tab = parse_single_table(io.BytesIO(data)).to_table(use_names_over_ids=True)
    ids = list(map(int, tab["source_id"]))
    check(len(ids) <= 31 and len(ids) == len(set(ids)), name + " IDs")
    return tab, set(ids)

fields = {f["field"]: {int(r["sourceId"]) for r in f["matches"] if r.get("strictSubset")} for f in source["fields"]}
whole = set.union(*fields.values())
check(len(whole) == sum(map(len, fields.values())) == 31, "Cohort mismatch")
flags, ids = table("flag")
check(ids == whole, "Incomplete flag query")
sampled, sampled_ids = table("coorte")
continuous, continuous_ids = table("continuo")
for name in ("controllo-sampled", "controllo-continuo"):
    check(table(name)[1] == {3209529524437651328}, name)
check(sampled_ids == {int(r["source_id"]) for r in flags if r["has_xp_sampled"]}, "Sampled flags disagree")
check(continuous_ids == {int(r["source_id"]) for r in flags if r["has_xp_continuous"]}, "Continuous flags disagree")
coefficients, coeff_ids = table("coefficienti")
check(continuous_ids == coeff_ids, "Continuous payload coverage mismatch")
for row in coefficients:
    for band in ("bp","rp"):
        n = int(row[f"{band}_n_parameters"])
        check(n == 55 and 0 < int(row[f"{band}_n_relevant_bases"]) <= n, "Unexpected basis count")
        for suffix, length in (("coefficients", n), ("coefficient_errors", n), ("coefficient_correlations", n*(n-1)//2)):
            values = np.ma.asarray(row[f"{band}_{suffix}"])
            check(values.shape == (length,) and not np.ma.getmaskarray(values).any() and np.isfinite(values).all(), "Malformed coefficient array")
            if suffix == "coefficient_errors":
                check((values > 0).all(), "Nonpositive coefficient error")
            if suffix == "coefficient_correlations":
                check((np.abs(values) <= 1).all(), "Invalid correlation")
result = {
    "schema": "BKL046_DECAM_XP_COVERAGE_V1", "queryAndResponseSha256": pins,
    "positiveControlBothTables": True, "cohort": len(whole),
    "fields": {
        name: {"sources":len(ids), "xpSampled":len(ids & sampled_ids), "xpContinuous":len(ids & continuous_ids),
               "continuousIds": sorted(map(str, ids & continuous_ids))}
        for name, ids in fields.items()
    },
    "continuousPayloadValidated": len(coeff_ids), "photometricResidualsComputed":False, "scientificClosures":0
}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
