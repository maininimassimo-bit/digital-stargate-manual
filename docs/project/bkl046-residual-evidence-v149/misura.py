"""Gate LMC replications on chip-level agreement with an embedded fit."""
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import sys
import warnings


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin, path
    return raw


def load(path, pin):
    scope = {"__name__": "verified_helper"}
    exec(compile(read(path, pin), str(path), "exec"), scope)
    return scope


def gate(data, sci, WCS, fits, np, compare, settings):
    header = sci.header
    active = WCS(header, data).celestial
    candidates = []
    for ext in data:
        if ext.name != "HDRLET" or ext.header.get("HDRNAME") != header.get("HDRNAME"):
            continue
        with fits.open(io.BytesIO(ext.data.tobytes())) as hdul:
            meta = hdul[0].header
            if meta.get("WCSNAME") != header["WCSNAME"] or meta.get("CATALOG") != "GAIAeDR3":
                continue
            part, = (h for h in hdul if h.name == "SIPWCS" and h.header["TG_EVER"] == sci.ver
                     and h.header["TG_ENAME"] == "SCI")
            other = WCS(part.header, hdul).celestial
            assert active.sip is not None and other.sip is not None
            assert all(x is not None for w in (active, other)
                       for x in (w.cpdis1,w.cpdis2,w.det2im1,w.det2im2))
            report = compare(np, active, other, sci.shape, settings["grid"])
            candidates.append(dict(index=ext.ver, date=meta.get("DATE"), embeddedMatches=meta.get("NMATCH"),
                                   activeMatches=header.get("NMATCHES"), **report))
    passing = [row for row in candidates if row["maxPx"] <= settings["maximumWcsDelta"]
               and row["embeddedMatches"] == row["activeMatches"] and row["activeMatches"]]
    return active, dict(state="QUALIFIED" if len(passing) == 1 else "ABSTAIN_PROVENANCE",
                        primaryName=header["WCSNAME"], checked=candidates)


def main():
    root, volume, packages, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(packages))
    import astropy
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    assert (astropy.__version__, np.__version__) == ("7.2.0", "2.3.5")

    pp = root / "protocollo.json"
    p = json.loads(pp.read_bytes())
    prev = volume / p["v147"]["folder"]
    headerlet = volume / p["v148"]["folder"]
    base = volume / p["v146"]["folder"]
    later = json.loads(read(prev / "protocollo.json", p["v147"]["protocol"]))
    v146 = json.loads(read(base / "protocollo.json", later["previousProtocol"]))
    read(headerlet / "riepilogo.json", p["v148"]["report"])
    compare = load(headerlet / "misura.py", p["v148"]["script"])["compare_wcs"]
    code = load(prev / "misura.py", p["v147"]["script"])
    peak, fixed = (code["helper"](volume / folder / "misura.py", entry["sha"], entry["function"])
                   for folder, entry in later["helpers"].items())
    cats = {key: code["catalog"](base / ("catalogo-" + key + ".csv"), value["sha"])
            for key, value in v146["catalogs"].items()}
    results = {}
    for folder, scope in p["manifests"].items():
        source = volume / folder
        manifest = json.loads(read(source / "acquisition.json", scope["sha"]))
        for entry in manifest["entries"]:
            name = entry["file"].removesuffix("_flc.fits")
            if name not in scope["include"]:
                continue
            path = source / "source" / entry["file"]
            assert path.stat().st_size == entry["bytes"] and digest(path) == entry["sha256"]
            records = {}
            with fits.open(path) as data:
                h = data[0].header
                assert h["ROOTNAME"].lower() == name and h["FILTER"] == "F606W"
                assert h["PROPOSID"] == scope["proposal"]
                assert h["DATE-OBS"] == scope["date"]
                for sci in (ext for ext in data if ext.name == "SCI"):
                    assert sci.header["BUNIT"] == "ELECTRONS"
                    active, evidence = gate(data, sci, WCS, fits, np, compare, p["gate"])
                    if evidence["state"] == "QUALIFIED":
                        evidence["diagnostic"] = code["measure"](
                            np, active, sci.data, data["ERR", sci.ver].data, data["DQ", sci.ver].data,
                            cats["default"], cats[scope["catalogue"]], peak, fixed, later["settings"])
                    records[str(sci.ver)] = evidence
            assert set(records) == {"1", "2"} and name not in results
            results[name] = records
    assert set(results) == {name for s in p["manifests"].values() for name in s["include"]}
    report = dict(schema=p["schema"], protocolSha256=digest(pp), exposures=results,
                  distinctVisits=2, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
