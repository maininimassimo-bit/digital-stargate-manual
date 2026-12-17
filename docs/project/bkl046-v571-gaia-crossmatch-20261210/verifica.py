"""Reconcile the archived Gaia DR3 cross-match with the same ESA TAP query."""
import argparse
import csv
from decimal import Decimal
from hashlib import file_digest, sha256
from io import StringIO
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZipFile


CAPSULE = "16276ed6372b09cec3f600cb0a0f77359b95c47c6367b42d98e0dd09d4d345fd"
SCOPE = "3fe2179e4a605f58d282f3b1f0008ceef4c04c45494111de8d22d2b331c7a2da"
REPORT = "70c40cc9f0288db22943778e2885e8a08d4d68f1c282beffe760f0cc496202a4"
QUERY_URL = "c5ba916f3bdd70cb8a56e2adc298e1622dbd264f73db4e4f1d6674fb9903cfd4"
CROSSMATCH = "gaiadr3.hipparcos2_best_neighbour"
SOURCE = "gaiadr3.gaia_source"
COLS = ("x.source_id", "x.original_ext_source_id", "x.angular_distance", "x.number_of_neighbours", "x.xm_flag",
        "g.ra", "g.dec", "g.ref_epoch", "g.pmra", "g.pmdec", "g.phot_g_mean_mag", "g.has_xp_sampled",
        "g.has_xp_continuous")
FIELDS = tuple(field.split(".")[1] for field in COLS)
ADQL = (r"SELECT " + re.escape(",".join(COLS)) + " FROM " + re.escape(CROSSMATCH) + " AS x JOIN " +
        re.escape(SOURCE) + r" AS g ON g\.source_id=x\.source_id WHERE x\.original_ext_source_id=[0-9]+"
        r" ORDER BY x\.source_id")
MAXIMUM = 65536


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read_report(capsule, member):
    with capsule.open("rb") as stream:
        need(file_digest(stream, "sha256").hexdigest() == CAPSULE, "Frozen capsule differs")
    with ZipFile(capsule) as archive, archive.open("objects/Conoscenza-PixInsight-v1.146.json") as entry:
        entry.seek(member["start"])
        raw = entry.read(member["endExclusive"] - member["start"])
    need(digest(raw) == REPORT, "Embedded report differs")
    row = json.loads(raw)
    need(row["url"] == row["finalUrl"] and digest(row["url"].encode()) == QUERY_URL and
         row["rowCount"] == len(row["rows"]) == 1 and set(row["rows"][0]) == set(FIELDS) and
         all(isinstance(value, str) for value in row["rows"][0].values()), "Frozen Gaia result differs")
    return row


class RefuseRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected Gaia redirect")


def query(url):
    target = urlsplit(url)
    args = parse_qs(target.query, strict_parsing=True)
    need((target.scheme, target.netloc, target.path, target.fragment) ==
         ("https", "gea.esac.esa.int", "/tap-server/tap/sync", "") and
         set(args) == {"REQUEST", "LANG", "FORMAT", "QUERY"} and args["REQUEST"] == ["doQuery"] and
         args["LANG"] == ["ADQL"] and args["FORMAT"] == ["csv"] and len(args["QUERY"]) == 1 and
         re.fullmatch(ADQL, args["QUERY"][0]), "Unexpected Gaia query")
    request = Request(url, headers={"Accept": "text/csv", "User-Agent": "DigitalStarGate-v571-reproducibility/1.0"})
    with build_opener(RefuseRedirect()).open(request, timeout=30) as reply:
        need(reply.status == 200 and reply.geturl() == url, "Unexpected Gaia response")
        raw = reply.read(MAXIMUM + 1)
    need(0 < len(raw) <= MAXIMUM, "Gaia response size differs")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""))
    rows = list(reader)
    need(tuple(reader.fieldnames) == FIELDS and len(rows) == 1 and None not in rows[0], "Gaia CSV schema differs")
    return rows[0], digest(raw)


def compare(original, current):
    same = set()
    numeric = {"angular_distance", "ra", "dec", "ref_epoch", "pmra", "pmdec", "phot_g_mean_mag"}
    for field in FIELDS:
        a, b = original[field], current[field]
        if a == b or (field in numeric and a and b and Decimal(a).is_finite() and Decimal(a) == Decimal(b)):
            same.add(field)
    return {"fieldCount": len(FIELDS), "matchingFields": len(same),
            "differingFields": sorted(set(FIELDS) - same), "sourceIdMatchesExactly": original["source_id"] == current["source_id"]}


def main(scope, first, second, output):
    need(digest(scope.read_bytes()) == SCOPE, "Frozen scope differs")
    with ZipFile(scope) as archive:
        reports = json.loads(archive.read("perimetro-locale.json"))["embeddedReports"]
    member, = [row for row in reports if row["id"] == "embedded/660"]
    stored = read_report(first, member)
    need(stored == read_report(second, member), "Archive copies differ")
    public, response_pin = query(stored["url"])
    result = {"schema": "BKL046_V571_GAIA_DR3_CROSSMATCH_REPLAY_V1", "capsuleSha256": CAPSULE,
              "embeddedReportSha256": REPORT, "queryUrlSha256": QUERY_URL, "sourceTables": [CROSSMATCH, SOURCE],
              "archiveCopiesVerified": 2, "responseSha256": response_pin,
              "rawResponseMatchesArchive": response_pin == stored["responseSha256"],
              "rowComparison": compare(stored["rows"][0], public), "associationPhysicallyValidated": False,
              "completeDistributionCleared": False, "publisherInvoked": False}
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for field in ("scope", "first", "second", "output"):
        args.add_argument(field, type=Path)
    paths = args.parse_args()
    main(paths.scope, paths.first, paths.second, paths.output)
