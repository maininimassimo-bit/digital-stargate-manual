from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json, re, sys, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROGRAMS = (14118, 14662, 13723, 16667)
KEYS = ("ROOTNAME", "PROPOSID", "INSTRUME", "DETECTOR", "FILTER", "TARGNAME", "EXPSTART",
        "EXPTIME", "EXPFLAG", "SCAN_TYP", "PCTECORR", "FLUXCORR", "RA_APER", "DEC_APER", "PA_APER")
LAST = 57599

def acquire(root, program, obs):
    uri = "mast:HST/product/" + obs + "_flc.fits"
    url = "https://mast.stsci.edu/api/v0.1/Download/file?" + urlencode({"uri": uri})
    path = root / "headers" / f"{obs}.bin"
    if path.exists():
        return program, obs
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"Range": f"bytes=0-{LAST}"}), timeout=20) as response:
                pattern = rf"bytes 0-{LAST}/([0-9]+)"
                match = re.fullmatch(pattern, response.headers.get("Content-Range", ""))
                if response.status != 206 or not match:
                    raise ValueError(f"Unexpected ranged response: {obs}")
                raw = response.read(LAST + 2)
                if len(raw) != LAST + 1 or not raw.startswith(b"SIMPLE  ="):
                    raise ValueError(f"Unexpected header bytes: {obs}")
            with path.open("xb") as output:
                output.write(raw)
            return program, obs
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504)):
                raise
            time.sleep(attempt + 1)

def inventory(root):
    result = {}
    for program in PROGRAMS:
        products = json.loads((root / f"{program}-products.json").read_bytes())["data"]
        for row in products:
            obs = row["obs_id"]
            if (not re.fullmatch(r"i[a-z0-9]{8}", obs) or row["dataRights"] != "PUBLIC"
                    or row["productFilename"] != f"{obs}_flc.fits"):
                continue
            if row["dataURI"] != f"mast:HST/product/{obs}_flc.fits":
                raise ValueError(f"Product URI differs: {obs}")
            if result.setdefault(obs, program) != program:
                raise ValueError(f"Product claimed by two programs: {obs}")
    return result

def records(root, inputs, fits):
    rows = []
    for obs, program in sorted(inputs.items()):
        raw = (root / "headers" / f"{obs}.bin").read_bytes()
        if len(raw) != LAST + 1:
            raise ValueError(f"Ranged product bytes differ: {obs}")
        prefix = BytesIO(raw)
        h = fits.Header.fromfile(prefix)
        if h["NAXIS"] != 0:
            raise ValueError(f"Unexpected primary data: {obs}")
        sci = fits.Header.fromfile(prefix)
        if sci["EXTNAME"] != "SCI":
            raise ValueError(f"Expected first SCI extension: {obs}")
        row = {k: h[k] for k in KEYS[:-3]}
        row.update({k: sci[k] for k in KEYS[-3:]})
        if (row["ROOTNAME"].lower(), row["PROPOSID"], row["INSTRUME"], row["DETECTOR"]) != (obs, program, "WFC3", "UVIS"):
            raise ValueError(f"Product identity differs: {obs}")
        rows.append(dict(observation=obs, headerSha256=sha256(raw).hexdigest(), **row))
    return rows

def main():
    root = Path(sys.argv[1])
    sys.path.insert(0, sys.argv[2])
    from astropy.io import fits
    (root / "headers").mkdir(exist_ok=True)
    inputs = inventory(root)
    with ThreadPoolExecutor(max_workers=12) as pool:
        for count, (p, obs) in enumerate(pool.map(lambda item: acquire(root, *item[::-1]), sorted(inputs.items())), 1):
            if count % 50 == 0:
                print(f"{count}/{len(inputs)} headers", flush=True)
    payload = dict(range=f"bytes=0-{LAST}", programs=PROGRAMS, rows=records(root, inputs, fits))
    with (root / "intestazioni.json").open("x", encoding="utf-8", newline="\n") as output:
        json.dump(payload, output, indent=2, sort_keys=True, allow_nan=False)
        output.write("\n")
    print(f"{len(inputs)} exact public FLC headers checked")

if __name__ == "__main__":
    main()

