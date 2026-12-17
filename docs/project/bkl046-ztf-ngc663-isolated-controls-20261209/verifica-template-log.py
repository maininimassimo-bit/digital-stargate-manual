"""Compare exact central PSF FWHM to the same-exposure pipeline logs."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).parent
COHORT = "216ad6fd995d7a315a8c1f1bd44c840bf2c9f66b9fccbcf916d92f7bbd07ecc9"
PRODUCTS = "a31025ad17dbc4c3b1f9b35d752edc9d384bac758f08447dd66d1d0d4af8b7cc"
PATTERN = r"daopsffitsci: fw_dao = ([0-9.]+) pix"


def verify(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(runtime):
    sys.path.insert(0,str(runtime))
    from astropy.io.fits import getheader

    frozen = json.loads(verify(ROOT / "coorte-r4.json",COHORT))
    products = json.loads(verify(ROOT / "prodotti-cumulativi-3.json",PRODUCTS))
    entries = {item["visit"]:next(a for a in item["attempts"] if a.get("file"))
               for item in products["products"] if item["product"]=="sciimgdaopsfcent"}
    logs = {item["visit"]:a for item in json.loads((ROOT / "log-acquisizione.json").read_bytes())
            for a in item["attempts"] if a.get("file")}
    output = []
    for row in frozen["selected"]["visits"]:
        ref = row["filefracday"]
        template = entries[ref]
        path = ROOT / template["file"]
        verify(path,template["sha256"])
        value = float(getheader(path)["FWHM"])
        log = logs.get(ref)
        record = dict(visit=ref,templateFwhmPixels=value,templateSha256=template["sha256"],
                      independentLogPresent=bool(log),logMatched=False)
        if log:
            log_contents = verify(ROOT / log["file"],log["sha256"]).decode("utf-8","replace")
            values = [float(x) for x in re.findall(PATTERN,log_contents)]
            if ref not in log_contents or len(values)!=1 or abs(values[0]-value)>1e-7:
                raise ValueError("Same exposure PSF and log mismatch")
            record.update(logMatched=True,logFwhmPixels=values[0],logSha256=log["sha256"])
        output.append(record)
    print(json.dumps(dict(schema="BKL046_ZTF_NGC663_TEMPLATE_LOG_MATCH_V1",cohortSha256=COHORT,
                          visits=output,photometryMeasured=False,nativeExecutions=0),
                     sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
