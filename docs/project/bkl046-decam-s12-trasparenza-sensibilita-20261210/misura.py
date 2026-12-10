"""Re-estimate held-out transparency after removing each detector block in turn."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "BKL046-DECam-S12-Trasparenza-Fuori-Blocco-20261210"
REPLAY = ROOT.parent / "BKL046-DECam-S12-Flat-Coppie-Disgiunte-20261210/misura.py"
PINS = {
    BASE / "misura.py": "7889728b79ee375545ea8b9489ca9b12ecbcaef4215e3202322d7f4d4345f72a",
    BASE / "riscontro.json": "2ea21d5a90ada685461f72d9e16d41a2ad0dba7d6f307c58f9e24c75abfa24b4",
    REPLAY: "3e57f5d26f6d977190381e4f9941667f7850554d400c26801a8faf2c8b17f6cb",
    ROOT / "PROTOCOLLO.md": "18e1682d61be668d3e4cb655fcad00d3d27ad8291ae18f9138cd2f541b5734de",
}


def calculate(np, positions, flux, count):
    observed = crossfit["calculate"](np, positions, flux, count)
    block = positions[:, 0] // 512
    omissions = {}
    for selected in np.unique(block):
        keep = block != selected
        indices = block[keep]
        if any(int((indices != held).sum()) < 12 for held in np.unique(indices)) or not keep.any():
            omissions[str(int(selected))] = None
            continue
        replica = crossfit["calculate"](np, positions[keep], flux[keep], int(keep.sum()))
        omissions[str(int(selected))] = replica["groups"]
    return {**observed, "omissions": omissions}


def reconcile(result, baseline):
    for group, comparison in result["comparisons"].items():
        prior = baseline["comparisons"][group]
        observed = comparison["groups"]
        expected = {label: {key: value for key, value in row.items() if key != "changeP95FromV462"}
                    for label, row in prior["groups"].items()}
        if observed != expected:
            raise ValueError(f"The complete sample no longer reproduces v463: {group}")
        values = comparison["omissions"]
        intervals = {}
        for label, row in observed.items():
            comparable = [scenario[label]["changes"] for scenario in values.values()
                          if scenario is not None and "changes" in scenario[label]]
            if "changes" not in row:
                continue
            intervals[label] = {"measurable": len(comparable), "total": len(values), "ranges": {}}
            for model, original in row["changes"].items():
                for metric, reference in original.items():
                    outcomes = [variant[model][metric] for variant in comparable]
                    intervals[label]["ranges"].setdefault(model, {})[metric] = (
                        {"min": min(outcomes), "max": max(outcomes),
                         "differentSign": sum((item > 0) - (item < 0) != (reference > 0) - (reference < 0)
                                              for item in outcomes)} if outcomes else None)
        comparison["omissionIntervals"] = intervals


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("sky", "zeros", "flats", "output"):
        cli.add_argument(name, type=Path)
    paths = cli.parse_args()
    files = {path: path.read_bytes() for path in PINS}
    if any(sha256(raw).hexdigest() != PINS[path] for path, raw in files.items()):
        raise ValueError("Frozen dependency differs")
    api = {"__name__": "pinned_flat_replay", "__file__": str(REPLAY)}
    exec(compile(files[REPLAY], str(REPLAY), "exec"), api)
    source = BASE / "misura.py"
    crossfit = {"__name__": "pinned_held_out", "__file__": str(source), "API": api}
    exec(compile(files[source], str(source), "exec"), crossfit)
    api["calculate"] = calculate
    with TemporaryDirectory(prefix="decam-detector-block-sensitivity-") as work:
        intermediate = Path(work) / "photometry.json"
        api["main"](paths.sky, paths.zeros, paths.flats, intermediate)
        result = json.loads(intermediate.read_bytes())
    reconcile(result, json.loads(files[BASE / "riscontro.json"]))
    result["schema"] = "BKL046_DECAM_S12_HELD_OUT_TRANSPARENCY_OMISSION_V1"
    result["v463ReportSha256"] = PINS[BASE / "riscontro.json"]
    result["protocolSha256"] = PINS[ROOT / "PROTOCOLLO.md"]
    with paths.output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")
