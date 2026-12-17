"""Replay the frozen M8 support analysis with a deeper, counted Gaia cone."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

BASE = Path("O:/BKL046-M8-ZTF-Qualifica-20261207")
PIN = "ae28e8a6945bd85cd9673e785461d606a379d29f035aa2deead0490a45910b20"
BASE_REPORT = "e8eaaea45ef3564608938a01c8e90f0b1d307f2ebed5a4d02f9540baa9809b8b"
GAIA = "c64fd3d3552d63fc43790b55756e857a6318aea737f44211fb59c84ff5d1bd93"
COUNT = "03dfb82336717897fe377ae89979943a09700c475935eacaca076f4c4e479c50"
CATALOG = "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv"


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"INTERFACE: {old}")
    return text.replace(old, new)


def main(raw_dir, output, flux_file):
    root = Path(__file__).parent
    records = list(csv.DictReader(StringIO(pinned(root / "gaia.csv", GAIA).decode("ascii"))))
    count, = csv.DictReader(StringIO(pinned(root / "count.csv", COUNT).decode("ascii")))
    ids = {int(row["source_id"]) for row in records}
    if len(records) != len(ids) or len(ids) != int(count["n"]):
        raise ValueError("GAIA_CONE_COUNT")
    base_report = json.loads(pinned(BASE / "risultato.json", BASE_REPORT))
    source = pinned(BASE / "verifica.py", PIN).decode("utf-8-sig")
    source = source.replace("BKL046-M8-M20-Gaia-v1/catalog-pilot/catalog.csv", CATALOG)
    source = replace_once(source, "047755c2b8a373538a11703caf8c5d2d864aba64390f62e6c79d4fa8bab76e69", GAIA)
    source = replace_once(source, 'float(row["phot_g_mean_mag"]) < 15:', 'float(row["phot_g_mean_mag"]) < 17.25:')
    source = replace_once(
        source,
        '                widths.append(result["momentGaussianEquivalentFwhmArcsec"])',
        '''                width = result["momentGaussianEquivalentFwhmArcsec"]
                widths.append(width)
                key = "G_below_15" if float(star["phot_g_mean_mag"]) < 15 else "G_15_to_17_25"
                magnitudes.setdefault(key, []).append(width)''',
    )
    source = replace_once(source, "        widths, rejected = [], Counter()", "        widths, rejected, magnitudes = [], Counter(), {}")
    source = replace_once(
        source,
        '        if len(widths) < 40:',
        '''        record["gaiaMagnitudeControls"] = {
            k: {"n": len(w), "fwhmP10P50P90Arcsec": np.percentile(w,[10,50,90]).tolist()}
            for k,w in magnitudes.items()
        }
        if len(widths) < 40:''',
    )
    source = replace_once(
        source,
        "        return dict(record, qualified=True, projectedSamples=",
        "        fluxes[ref] = flux.astype(np.float64)\n        return dict(record, qualified=True, projectedSamples=",
    )
    source = replace_once(
        source,
        '    with output.open("x",',
        '''    evidence["gaiaCone"] = {"rows": gaia_rows, "countSha256": gaia_count_hash, "isolationMagnitudeLimit": 18,
                           "centroidMagnitudeInterval": [11.5,17.25], "isolationArcsec":10}
    evidence["previousCoverage"] = {"sha256": previous_report_hash, "qualifiedNights": previous_report["qualifiedDistinctNights"],
                                     "coverage": previous_report["coverage"]}
    with flux_target.open("xb") as stream:
        np.savez_compressed(stream, **fluxes)
    evidence["convolvedFluxSha256"] = sha256(flux_target.read_bytes()).hexdigest()
    with output.open("x",''',
    )
    scope = {
        "__name__": "pinned_m8_support",
        "fluxes": {},
        "flux_target": flux_file,
        "gaia_rows": len(ids),
        "gaia_count_hash": COUNT,
        "previous_report_hash": BASE_REPORT,
        "previous_report": base_report,
    }
    exec(compile(source, str(BASE / "verifica.py"), "exec"), scope)
    scope["main"](raw_dir, output)


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
