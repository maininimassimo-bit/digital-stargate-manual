"""Replay the pair analysis with the pinned expanded PS1 selection."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def catalog_index(raw):
    rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    result = {row["objID"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicated catalog sources")
    return result


def main(orion, previous, pair, isolated, calibration, output):
    root = Path(__file__).parent
    authority = "40148430c447c5050769222886ec53bd323317d80508bd98e0ac397b9de33d46"
    acquisition_pin = "9a4b06578ed044578ff45fa161a21a7dac265e71060ebe1b2f278bab927dd469"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    acquisition = json.loads(pinned(root / "acquisizione.json", acquisition_pin))
    base = json.loads(pinned(previous / "protocollo.json", plan["narrowPlan"]))
    prior = json.loads(pinned(previous / "riscontro-ampio.json", plan["wideResult"]))
    pinned(previous / "misura-copertura-ampia.py", plan["wideEngine"])
    if prior["completePairs"] != 3 or prior["fullTransferSupport"] or acquisition["protocolSha256"] != authority:
        raise ValueError("Unexpected baseline or acquisition protocol")
    catalog = root / "ps1-ampio.csv"
    expanded = catalog_index(pinned(catalog, acquisition["catalogSha256"]))
    before = catalog_index(pinned(orion / "ps1.csv", base["orionCatalog"]))
    common = expanded.keys() & before.keys()
    unchanged = sum(expanded[ident] == before[ident] for ident in common)
    if len(expanded) != acquisition["rows"] or len(common) != len(before) or unchanged != len(before):
        raise ValueError("Earlier nested cone did not reproduce on the larger query")
    model_plan = dict(base, schema=plan["schema"], candidateRadiusArcsec=plan["candidateRadiusArcsec"],
                      orionCatalog=acquisition["catalogSha256"])
    if plan["coneRadiusDeg"] * 3600 - model_plan["candidateRadiusArcsec"] < 10:
        raise ValueError("Catalog guard band too narrow")

    def load_wide(driver):
        driver = Path(driver)
        source = pinned(driver, model_plan["orionSource"]).decode()
        source = once(source, '        cut=Cutout2D(f[0].data,position,(600,600),wcs=WCS(hdr).celestial,mode="strict",copy=True)\n    return cut.data,hdr,cut.wcs',
                      '        pixels=f[0].data.copy()\n        celestial=WCS(hdr).celestial\n    return pixels,hdr,celestial')
        modules = {"__file__": str(driver), "__name__": "orion_wide_images"}
        exec(compile(source, str(driver), "exec"), modules)
        return modules

    driver = previous / "misura.py"
    source = pinned(driver, plan["narrowEngine"]).decode()
    source = once(source, plan["narrowPlan"], authority)
    source = once(source, '    plan = json.loads(pinned(root / "protocollo.json", authority))', "    plan = model_plan")
    source = once(source, "        q = runpy.run_path(str(driver))", "        q = load_wide(driver)")
    source = once(source, '    pinned(orion / "ps1.csv", plan["orionCatalog"])', '    pinned(catalog, plan["orionCatalog"])')
    source = once(source, '    pairs = methods["catalog_pairs"](np, orion / "ps1.csv", policy)',
                  '    pairs = methods["catalog_pairs"](np, catalog, policy)')
    modules = dict(__file__=str(driver), __name__="orion_pair_expanded",
                   model_plan=model_plan, load_wide=load_wide, catalog=catalog)
    exec(compile(source, str(driver), "exec"), modules)
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="bkl046-orion-catalog-", dir=temp_root) as tmp:
        scratch = Path(tmp).resolve(strict=True)
        if scratch.parent != temp_root or not scratch.name.startswith("bkl046-orion-catalog-"):
            raise ValueError("Temporary output root differs")
        measured = scratch / "fit.json"
        modules["main"](orion, pair, isolated, calibration, measured)
        report = json.loads(measured.read_bytes())
    original_ids = set(prior["completePairIds"])
    present = original_ids.intersection(report["completePairIds"])
    report.update(acquisitionSha256=acquisition_pin, catalogSha256=acquisition["catalogSha256"],
                  expandedCatalogRows=len(expanded), originalCatalogRows=len(before), exactOverlapRows=unchanged,
                  originalCompletePairsRecovered=len(present))
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
