"""Associate the active WCS with its trailer, then compare present-day epoch hypotheses."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit
import warnings


def helper(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    scope = {"__name__": "verified_helper"}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def main():
    root, volume, dependencies, output = map(Path, sys.argv[1:])
    sys.path[:0] = [str(root), str(dependencies)]
    import astropy
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    from riscontro import digest, header_agrees, open_inputs, read

    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    assert (astropy.__version__, np.__version__) == ("7.2.0", "2.3.5")
    p = root / "protocollo.json"
    protocol = json.loads(p.read_bytes())
    previous = volume / "BKL046-WFC3-LMC-WCS-repliche-v1"
    old = json.loads(read(previous / "riepilogo.json", protocol["previousReport"]))
    old_protocol = json.loads(read(previous / "protocollo.json", protocol["previousProtocol"]))
    previous_astrometry = old_protocol["v147"]
    path = volume / previous_astrometry["folder"]
    settings = json.loads(read(path / "protocollo.json", previous_astrometry["protocol"]))
    methods = helper(path / "misura.py", previous_astrometry["script"])
    peak, fixed = (methods["helper"](volume / folder / "misura.py", entry["sha"], entry["function"])
                   for folder, entry in settings["helpers"].items())

    folder = "BKL046-WFC3-LMC-visite-distinte-v1"
    manifest = json.loads(read(volume / folder / "acquisition.json", old_protocol["manifests"][folder]["sha"]))
    records = {entry["file"]: entry for entry in manifest["entries"]}
    receipts = json.loads(read(root / "cataloghi.json",
        "f5c6f97310592464a2aa12cd9293a0d44f468e0ed20681256a62dcae7886f869"))
    findings = {}
    for name, trailer in open_inputs(root, protocol, fits):
        observations = {}
        for mode, epoch in (("default", "2016"), ("observed", protocol["nominalEpoch"])):
            file = f"{name}-{mode}.csv"
            receipt = receipts[file]
            url = urlsplit(receipt["url"])
            assert (url.scheme, url.hostname, url.path) == (
                "https", "gsss.stsci.edu", "/webservices/vo/CatalogSearch.aspx")
            parameters = parse_qs(url.query)
            assert parameters.pop("EPOCH", []) == ([epoch] if mode == "observed" else [])
            assert {k: v[0] for k, v in parameters.items()} == trailer["visibleQuery"]
            path = root / file
            assert path.stat().st_size == receipt["bytes"]
            rows = methods["catalog"](path, receipt["sha256"])
            assert all(row["epoch"] == epoch and row["ref_epoch"] == "2016" for row in rows.values())
            observations[mode] = rows
        reference, moved = observations["default"], observations["observed"]
        assert reference.keys() == moved.keys()
        assert any(reference[key]["ra"] != row["ra"] for key, row in moved.items())
        filename = name + "_flc.fits"
        path = volume / folder / "source" / filename
        assert path.stat().st_size == records[filename]["bytes"] and digest(path) == records[filename]["sha256"]
        chips = {}
        with fits.open(path) as data:
            header = data[0].header
            assert header["ROOTNAME"].lower() == name and header["FILTER"] == "F606W"
            assert header["DATE"] == trailer["processingDate"]
            assert header["DATE-OBS"] == protocol["date"] and header["PROPOSID"] == protocol["proposal"]
            assert f"{Time(header['DATE-OBS']).decimalyear:.3f}" == protocol["nominalEpoch"]
            for index in trailer["updateHdu"]:
                sci = data[index]
                assert sci.name == "SCI" and sci.header["BUNIT"] == "ELECTRONS"
                comparator = old["exposures"][name][str(sci.ver)]
                assert comparator["state"] == "ABSTAIN_PROVENANCE"
                earlier, = comparator["checked"]
                assert earlier["activeMatches"] == trailer["matches"] != earlier["embeddedMatches"]
                agrees = header_agrees(sci.header, name, trailer)
                assert agrees
                wcs = WCS(sci.header, data).celestial
                result = methods["measure"](np, wcs, sci.data, data["ERR", sci.ver].data,
                                            data["DQ", sci.ver].data, reference, moved, peak, fixed,
                                            settings["settings"])
                chips[str(sci.ver)] = dict(activeHeaderMatchesTrailer=agrees,
                    previousEmbeddedMatches=earlier["embeddedMatches"], diagnostic=result)
        assert set(chips) == {"1", "2"}
        findings[name] = dict(trailer=trailer, commonSources=len(reference), chips=chips)
    assert set(findings) == set(protocol["include"])
    report = dict(schema=protocol["schema"], protocolSha256=digest(p), exposures=findings,
                  originalCatalogueRecovered=False, nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
