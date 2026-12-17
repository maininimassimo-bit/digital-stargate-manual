"""Reconcile byte-verified public IRSA responses without publishing raw logs."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys

EXPECTED = "ztf_20170101_zr_c08_q1_lownuflat.fits"


def check(path, row):
    body = path.read_bytes()
    if len(body) != row["readBytes"] or sha256(body).hexdigest() != row["sha256"]:
        raise ValueError(f"Different response bytes: {path.name}")
    return body


def source(directory):
    report = json.loads((directory / "riscontro.json").read_bytes())
    if report["schema"] != "BKL046_ZTF_STARFLAT_ARCHIVE_SCREEN_V1" or len(report["probes"]) != 10:
        raise ValueError("Unexpected acquisition")
    verified = {}
    for row in report["probes"]:
        name = row["probe"]
        if "sha256" in row:
            body = check(directory / f"{name}.bin", row)
            if row["kind"] == "metadata" and row["status"] == 200:
                reader = csv.DictReader(StringIO(body.decode("utf-8-sig")))
                if not {"caltype", "cid"}.issubset(reader.fieldnames or ()):
                    raise ValueError("Unexpected metadata schema")
                rows = list(reader)
                if (len(rows) != row["rows"] or sorted({r["caltype"] for r in rows}) != row["calTypes"]
                        or any(r["cid"] == "28025" for r in rows) != row["containsExactCid28025"]):
                    raise ValueError("Metadata receipt differs")
            if row["kind"] == "fitsHeader" and body.startswith(b"SIMPLE  =") != row["fitsSignature"]:
                raise ValueError("FITS signature differs")
            if row["kind"] == "log" and row["status"] == 200:
                verify_log(body, name, row)
        verified[name] = row
    if (verified["positive-cid"].get("rows") != 1
            or verified["positive-cid"].get("calTypes") != ["hifreqflat"]
            or not verified["positive-fits"].get("fitsSignature")):
        raise ValueError("Public path positive control failed")
    return verified


def verify_log(body, name, row):
    exposure = name.removeprefix("orion-") if name not in ("orion-retry", "orion-alternate") else "20190107228704"
    if f"ztf_{exposure}_".encode() not in body or b"inpquadimg" not in body:
        raise ValueError("Unexpected exposure in log")
    matches = re.findall(rb"(?m)^inploflat\s*=\s*(\S+)$", body)
    if len(matches) != 1 or matches[0].decode("ascii").split("/")[-1] != row["starflatBasename"]:
        raise ValueError("Starflat log record differs")


def run(root, output):
    snapshots = [source(root / label) for label in ("prima", "seconda")]
    if set(snapshots[0]) != set(snapshots[1]):
        raise ValueError("Requested probes differ")
    retries = json.loads((root / "retry.json").read_bytes())
    retry_entries = {}
    for row in retries:
        name = row["probe"]
        if "sha256" in row:
            body = check(root / f"{name}.bin", row)
            if row["status"] == 200 and name.startswith("orion-"):
                verify_log(body, name, row)
            if name == "starflat-alternate":
                row["fitsSignature"] = body.startswith(b"SIMPLE  =")
        retry_entries[name] = row
    log_names = sorted(n for n in snapshots[0] if n.startswith("orion-"))
    orion = {}
    for name in log_names:
        rows = [snap[name] for snap in snapshots]
        if name == "orion-20190107228704":
            rows += [retry_entries[n] for n in ("orion-retry", "orion-alternate")]
        orion[name.removeprefix("orion-")] = dict(
            statuses=[r.get("status", 0) for r in rows],
            names=sorted({r["starflatBasename"] for r in rows if "starflatBasename" in r}),
        )
    checks = {
        name: [snap[name] for snap in snapshots]
        for name in ("cid-28025", "positive-cid", "low-frequency-roster", "ccd8-q1-2018-june",
                     "starflat-fits", "positive-fits")
    }
    checks["starflat-fits"].append(retry_entries["starflat-alternate"])
    m20_raw = (root / "source-m20.json").read_bytes()
    if sha256(m20_raw).hexdigest() != "a78de61a34678697c24a137efabecd73bc91f32c968528c1a595a9265cb5a6e7":
        raise ValueError("Unexpected M20 source")
    m20 = json.loads(m20_raw)["logStatistics"]["8"]
    if len(m20) != 4 or {r["starflatFile"] for r in m20.values()} != {EXPECTED}:
        raise ValueError("Unexpected M20 starflat roster")
    result = dict(schema="BKL046_ZTF_STARFLAT_PUBLIC_SCOPE_V1", m20ConfirmedCcd08Logs=len(m20),
                  cid=28025, expectedBasename=EXPECTED, orionLogs=orion, publicChecks=checks,
                  publishedProductConfirmed=any(row.get("fitsSignature") is True
                                                for row in checks["starflat-fits"]),
                  independentFullFitsCompared=False, scientificClosures=0, nativeExecutions=0)
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if output.exists():
        if output.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with output.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
