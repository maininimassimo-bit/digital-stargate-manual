"""Replay v462 with the transparency scales estimated outside each test block."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
BASELINE = ROOT.parent / "BKL046-DECam-S12-Flat-Coppie-Disgiunte-20261210"
PIN = "3e57f5d26f6d977190381e4f9941667f7850554d400c26801a8faf2c8b17f6cb"
REPORT_PIN = "0cdbc5ab0340990e158430fea3a117b803c2ba0a14940adf21429053ae9c1e1d"
PROTOCOL_PIN = "6c414ea7cf8fbe59d182e94bdca237e15953719026c5bfc1ae55d402e7c9b933"


def calculate(np, positions, flux, original_count):
    brightness = np.median(flux[:, :, 0], axis=1)
    memberships = {"all": np.ones(len(flux), dtype=bool), "upTo10000": brightness <= 10000,
                   "above10000": brightness > 10000}
    block = (positions[:, 0] // 512).astype(int)
    spreads = np.empty((len(flux), flux.shape[2]))
    scales_used = {}
    for selected in np.unique(block):
        test = block == selected
        training = flux[~test, :, 0]
        if len(training) < 12:
            raise ValueError(f"Too few sources outside detector block {selected}")
        scales = np.median(training / training[:, [0]], axis=0)
        spreads[test] = np.expm1(np.ptp(np.log(flux[test] / scales[None, :, None]), axis=1))
        scales_used[str(int(selected))] = {"trainingSources": len(training), "testSources": int(test.sum()),
                                           "relativeScales": scales.tolist()}
    groups = {}
    for label, selection in memberships.items():
        count = int(selection.sum())
        groups[label] = {"sources": count}
        if count >= 12:
            p95 = np.quantile(spreads[selection], .95, axis=0)
            groups[label]["p95Spread"] = dict(zip(API["MODELS"], p95.tolist(), strict=True))
            groups[label]["changes"] = {
                name: {"flatMinusOverscan": float(p95[2 + 2*i] - p95[0]),
                       "biasWithFlatMinusFlat": float(p95[3 + 2*i] - p95[2 + 2*i])}
                for i, name in enumerate(API["NAMES"])}
    return {"v461Sources": original_count, "excludedComparedToV461": original_count - len(flux),
            "scaleTrainingByBlock": scales_used, "groups": groups}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sky", "zeros", "flats", "output"):
        cli.add_argument(name, type=Path)
    paths = cli.parse_args()
    source = BASELINE / "misura.py"
    raw = source.read_bytes()
    report = (BASELINE / "riscontro.json").read_bytes()
    protocol = (ROOT / "PROTOCOLLO.md").read_bytes()
    if [sha256(data).hexdigest() for data in (raw, report, protocol)] != [PIN, REPORT_PIN, PROTOCOL_PIN]:
        raise ValueError("Frozen v462 program differs")
    API = {"__name__": "pinned_flat_crossfit", "__file__": str(source)}
    exec(compile(raw, str(source), "exec"), API)
    API["calculate"] = calculate
    # Preserve the frozen FITS integrity and photometry checks in the parent entry point.
    with TemporaryDirectory(prefix="decam-held-out-transparency-") as work:
        intermediate = Path(work) / "parent.json"
        API["main"](paths.sky, paths.zeros, paths.flats, intermediate)
        result = json.loads(intermediate.read_bytes())
    old = json.loads(report)["comparisons"]
    for group, comparison in result["comparisons"].items():
        for label, row in comparison["groups"].items():
            previous = old[group]["groups"][label]
            if row["sources"] != previous["sources"]:
                raise ValueError("Common sample differs from v462")
            if "p95Spread" in row:
                row["changeP95FromV462"] = {name: value - previous["p95Spread"][name]
                                            for name, value in row["p95Spread"].items()}
    result["schema"] = "BKL046_DECAM_S12_BLOCK_HELD_OUT_TRANSPARENCY_V1"
    result["v462ProtocolSha256"] = result["protocolSha256"]
    result["protocolSha256"] = PROTOCOL_PIN
    with paths.output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")
