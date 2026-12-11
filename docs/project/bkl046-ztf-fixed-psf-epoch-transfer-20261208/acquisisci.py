"""Freeze archive selection and acquire PS1 coordinates and ZTF center PSFs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import csv
from io import StringIO
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT = Path(__file__).parent
PLAN_SOURCE = Path("O:/BKL046-ZTF-M20-Replica-Multiennale-Copertura-Coppie-20261208/riscontro.json")
DESIGN_SOURCE = Path("O:/BKL046-ZTF-M20-PSF-Griglia-Estesa-20261208/riscontro.json")
INPUTS = {
    "acquisizione.json": "f322e533974308888bd78f22a70ab0a8e30ea8bf38cb6e95b4f98b866f38f646",
    "recupero.json": "538b2fba15d92d95f3f00be7f814f134917f1881cba61cf61ba1145951953a85",
    "recupero-2.json": "710dab837f564246ffe5c932804b2608d1fc586273e09d325cd4b609902166ae"
}
CATALOG = "https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/mean.csv"
CATALOG_ARGS = {"ra": "270.675", "dec": "-22.971667", "radius": "0.14", "pagesize": "50000",
                "nDetections.gte": "2",
                "columns": "[objID,raMean,decMean,nDetections,nr,rMeanPSFMag,rMeanPSFMagErr,rMeanKronMag]"}


def digest(raw):
    return sha256(raw).hexdigest()


def exact(path, pin):
    raw = path.read_bytes()
    if digest(raw) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def save(name, value):
    with (ROOT/name).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(value, file, indent=2, sort_keys=True)
        file.write("\n")


def fetch(url, limit):
    with urlopen(Request(url,headers={"User-Agent":"DigitalStarGate-archive-research/1.0"}),timeout=14) as response:
        raw = response.read(limit+1)
    if len(raw) > limit or not raw:
        raise ValueError("Unexpected product size")
    return raw


def psf(ref):
    name = f"ztf_{ref}_000282_zr_c11_o_q2_sciimgdaopsfcent.fits"
    url = f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{name}"
    attempted = []
    for address in (url,url+"?download=1"):
        try:
            raw = fetch(address,65536)
            if not raw.startswith(b"SIMPLE  =") or len(raw)%2880:
                raise ValueError("Not a FITS stream")
        except (URLError, TimeoutError, ValueError) as error:
            attempted.append({"url":address,"error":str(error)})
            continue
        with (ROOT/"psf"/name).open("xb") as file:
            file.write(raw)
        return {"ref":ref,"file":name,"url":address,"sha256":digest(raw),"attempts":attempted}
    return {"ref":ref,"file":name,"unavailable":True,"attempts":attempted}


def main():
    plan_pin = "0acb480c274e1c2118289ceb111f7aa63cf39762514edfac51ec0139845d3407"
    design_pin = "f29ac09af70951a1c7bf8193e29df461efa1bb6a1fb0c86b7676a3390deb2b5d"
    roster = json.loads(exact(PLAN_SOURCE,plan_pin))
    historic = json.loads(exact(DESIGN_SOURCE,design_pin))
    pairs = [{"group":entry["group"],"visits":entry["visits"]}
             for entry in roster["comparisons"] if entry["complete"] is True]
    refs = sorted(ref for entry in pairs for ref in entry["visits"])
    old = set(historic["folds"][0]["visits"])
    if len(refs) != len(set(refs)) or set(refs) & old or len(refs) != 20:
        raise ValueError("Changed independent roster")
    # Primary factor is the modal shared-pair choice in the frozen 2019 result.
    from collections import Counter
    figures = Counter(row["models"]["sharedPair"]["factors"][0]
                      for fold in historic["folds"] for row in fold["photometry"])
    if figures.most_common(1) != [(1.1,13)]:
        raise ValueError("Training factor changed")
    save("protocollo.json",{
        "schema":"BKL046_ZTF_EPOCH_TRANSFER_PROTOCOL_V1", "trainingReportSha256":design_pin,
        "pairPlanSha256":plan_pin, "cutoutManifestSha256":INPUTS, "pairs":pairs,
        "distinctDatesFromTraining":True, "factorPrimary":1.1, "factorNominal":1,
        "factorSecondary":0.85,
        "secondaryScope":"Descriptive sensitivity only. No selections fit to evaluation visits.",
        "target":[270.675,-22.971667], "field":282, "ccd":11, "quadrant":2, "filter":"zr",
        "minimumPairsStars":8,
        "catalogQuery":CATALOG+"?"+urlencode(CATALOG_ARGS),
        "stellarCuts":"15 <= r <= 19.5, 0 <= r error <= 0.03, nr >= 4, absolute PSF minus Kron <= 0.12, no other catalogue source within 12 arcsec.",
        "stamps":"Fixed catalogue positions, planar nuisance, 9x9 pixels, 90 percent PSF mass, shared stars across widths within each pair. Reject saturation and masks outside bits 2050.",
        "primaryEndpoint":"Median absolute pair magnitude difference; also report centered P90. Compare the same stars within the pair. Every pair and all attrition retained."
    })
    (ROOT/"psf").mkdir()
    with ThreadPoolExecutor(max_workers=5) as pool:
        future = pool.submit(fetch,CATALOG+"?"+urlencode(CATALOG_ARGS),8_000_000)
        results = list(pool.map(psf,refs))
        catalog = future.result()
    rows = list(csv.DictReader(StringIO(catalog.decode("utf-8-sig"))))
    if not rows or len(rows)>=50000 or set(rows[0]) != {"objID","raMean","decMean","nDetections","nr",
                                                       "rMeanPSFMag","rMeanPSFMagErr","rMeanKronMag"}:
        raise ValueError("Unexpected catalogue response")
    with (ROOT/"ps1.csv").open("xb") as file:
        file.write(catalog)
    save("acquisizione.json", {"catalogSha256":digest(catalog),"catalogRows":len(rows),"psfProducts":results})
    print(json.dumps({"catalogRows":len(rows),"psfAvailable":sum(not row.get("unavailable") for row in results)}))


if __name__ == "__main__":
    main()