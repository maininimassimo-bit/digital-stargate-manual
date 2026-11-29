from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
wcs = Path(r"O:\BKL046-UVIS-F814W-omega-dq256-wcs-v2")
frames = Path(r"O:\BKL046-UVIS-F814W-omega-WCS-FITS-v1\registered")
sources = {
    "controls": (Path(r"O:\BKL046-Omega-veto-gemella-controlli-v1\riscontro.json"), "78861083b9c5079c5fd6d350d7ef6dcdc305d08ac418f6f84169cbddfbc1cc35"),
    "stellar": (Path(r"O:\BKL046-UVIS-F814W-omega-dq256-perdite-fpr-v1\riscontro-pixel-pose-gemelle.json"), "8feea2e9fbeddd1e56488b7973571be0890a479d32a756bc51627c399e79ce39"),
    "selection": (wcs / "controlli-indipendenti.json", "d3de4f1bd23a44753a1a6d0054d2d72c9ac5741167166206839affc773a42aef"),
    "inputs": (wcs / "inputs.json", "3e163b5dc6aee0e49e95eabcc38def44c52d0553fe56d34223b5b9eb15a0143c"),
}
lib = run_path(str(wcs / "controlli-indipendenti.py"))
np, fits = lib["np"], lib["fits"]

def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def read(path, pin):
    assert sha(path) == pin, path
    return json.loads(path.read_bytes())

def neighborhood(scene, x, y):
    patch = scene[y-1:y+2, x-1:x+2].reshape(-1)
    if len(patch) != 9 or not np.isfinite(patch).all():
        return None
    adjacent = np.delete(patch, 4)
    return float(patch[4] - np.median(adjacent)), bool(patch[4] >= adjacent.max())

def diagnose(scenes, root, ext, xy, peer, peer_ext, peer_xy):
    scene, errors = scenes[root, ext]
    signal = neighborhood(scene, *xy)
    comparison = neighborhood(scenes[peer, peer_ext][0], *peer_xy)
    sigma = float(errors[xy[1], xy[0]])
    assert signal is not None and comparison is not None and np.isfinite(sigma) and sigma > 0
    excess, peak = signal
    matched = comparison[0] < excess / 4
    return dict(excess=excess, score=excess/sigma, localPeak=peak, peerExcess=comparison[0],
                quarterExcess=matched, keepVeto=peak and excess >= 20*sigma and matched)

def summarize(rows):
    counts = Counter(total=len(rows))
    for row in rows:
        counts.update(keepVeto=int(row["keepVeto"]), nearestBefore=int(row["nearest"]),
                      fourBefore=int(row["four"]), nearestAfter=int(row["nearest"] and not row["keepVeto"]),
                      fourAfter=int(row["four"] and not row["keepVeto"]))
    return counts

def main():
    assert sys.argv[1:] in ([], ["--verify"])
    loaded = {key: read(*location) for key, location in sources.items()}
    controls, starlight, selection, inputs = (loaded[key] for key in ("controls", "stellar", "selection", "inputs"))
    with ExitStack() as stack:
        scenes, chips = {}, {}
        for root, row in inputs["frames"].items():
            path = frames / row["file"]
            assert sha(path) == row["sha256"] and row["seconds"] == 697
            image = stack.enter_context(fits.open(path, memmap=False))
            for i in (1, 2):
                sci = image["SCI", i]
                scenes[root, i] = sci.data, image["ERR", i].data
                chips[root, sci.header["CCDCHIP"]] = i
        evaluated = []
        assert sum(len(group["events"]) for group in controls["groups"].values()) == 1024
        for name, group in controls["groups"].items():
            root, ext = name.split("/SCI")
            selected = selection["selected"][name]
            for item, prior in zip(group["events"], selected["events"], strict=True):
                assert item["xy"] == [prior["x"], prior["y"]]
                if not item["eligible"]:
                    continue
                row = diagnose(scenes, root, int(ext), item["xy"], selected["peerRoot"],
                               item["peerExt"], item["nearestXY"])
                assert row["excess"] == prior["excess"] and abs(row["score"] - prior["score"]) < 0.0001
                assert row["peerExcess"] == item["peerExcess"] and row["quarterExcess"] == item["quarterExcessReconfirmed"]
                evaluated.append(dict(row, frame=name, xy=item["xy"], nearest=item["nearestReadmitted"],
                                      four=item["allFourReadmitted"]))
        stellar = []
        for case in starlight["evidence"]:
            root, peer, chip = (case[key] for key in ("long", "peer", "chip"))
            for item in case["positions"]:
                row = diagnose(scenes, root, chips[root, chip], item["first"]["detectorXY"], peer,
                               chips[peer, chip], item["peerClosest"]["detectorXY"])
                stellar.append(dict(row, gaiaDR3=case["gaiaDR3"], xy=item["relativeXY"],
                    trail=item["trail"], nearest=item["peerClosest"]["usableByUnsaturatedCriteria"],
                    four=item["allPeerNeighborsUsableByUnsaturatedCriteria"]))
    assert len(evaluated) == 764 and len(stellar) == 11
    result = dict(protocolSha256=sha(base / "protocollo.json"), inputs={key: pin for key, (_, pin) in sources.items()},
                  summaries=dict(control=summarize(evaluated), stellar=summarize(stellar)), controlPanelTotal=1024,
                  controls=evaluated, stellar=stellar, groundTruth=False, independentValidation=False, scientificClosures=0)
    raw = (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    out = base / "riscontro.json"
    if sys.argv[1:]:
        assert out.read_bytes() == raw
    else:
        with out.open("xb") as handle:
            handle.write(raw)
    print(json.dumps(result["summaries"]))

if __name__ == "__main__":
    main()
