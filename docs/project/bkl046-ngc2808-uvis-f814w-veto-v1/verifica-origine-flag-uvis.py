"""Compare the focal UVIS veto pixels with the pinned FLC and replay mask."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

base = Path(__file__).resolve().parent
masks = Path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1")
flc = Path(r"O:\BKL046-NGC2808-F814W-UVIS-v1")
target = "ib4605gnq"
record = "riscontro-veto-uvis.json"

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def main():
    assert sys.argv[1:] in ([], ["--verify"])
    verify = bool(sys.argv[1:])
    runner = run_path(str(masks / "verifica-flusso-uvis-maschere.py"))
    fits = runner["fits"]
    focus = json.loads((base / record).read_bytes())["target"]
    assert focus["long"] == target and focus["rejectedBy"] == dict(pixelCount=False, core=True, trail=True)
    pins = json.loads((masks / "inputs.json").read_bytes())["frames"]
    manifest = json.loads((masks / "esito-guest.json").read_bytes())["manifest"]
    pinned = flc / "flc" / pins[target]["file"]
    assert digest(pinned) == pins[target]["sha256"]
    rows = []
    with fits.open(pinned, memmap=False) as frames:
        extension, = [i for i in (1,2) if frames["SCI",i].header["CCDCHIP"] == 1]
        mask_leaf = f"{target}_sci{extension}_crmask.fits"
        mask_path = masks / "export" / mask_leaf
        assert digest(mask_path) == manifest[mask_leaf]
        with fits.open(mask_path, memmap=False) as product:
            for row in focus["excludedAperturePixels"]:
                if not row["core"]:
                    continue
                failure, = row["failedFrames"]
                assert failure["frame"] == target and failure["chip"] == 1 and failure["numeric"]
                x,y = failure["detectorXY"]
                original = int(frames["DQ",extension].section[y:y+1,x:x+1][0,0])
                mask_value = int(product[0].section[y:y+1,x:x+1][0,0])
                current = failure["dq"]
                assert mask_value == 0 and current == (original & 0xEFFF) | 4096
                rows.append(dict(detectorXY=[x,y], relativeXY=row["relativeXY"], trail=row["trail"],
                    archivedDq=original, candidateDq=current, replayMask=mask_value,
                    newlyFlaggedInReplay=not bool(original & 4096)))
    assert len(rows) == 8 and sum(row["trail"] for row in rows) == 5
    original_path = flc / "riscontro-carica-uvis-f814w.json"
    replay_path = masks / "riscontro-flusso-uvis-maschere.json"
    first = json.loads(original_path.read_bytes())["trials"]
    second = json.loads(replay_path.read_bytes())["records"]
    keys = lambda row: (row["gaiaDR3"],row["long"])
    original = {keys(row):row["status"] for row in first}
    assert len(original) == len(first) == len(second) == len({keys(row) for row in second}) == 124
    assert set(original) == {keys(row) for row in second}
    transitions = Counter(original[keys(row)] + " -> " + row["status"] for row in second)
    output = dict(target=target, rows=rows, newlyFlagged=sum(row["newlyFlaggedInReplay"] for row in rows),
        originalFlagged=sum(not row["newlyFlaggedInReplay"] for row in rows),
        archiveFitsSha256=digest(pinned), maskSha256=digest(mask_path),
        originalReportSha256=digest(original_path), replayReportSha256=digest(replay_path),
        vetoReportSha256=digest(base / record), transitions=transitions, scientificClosures=0)
    out = base/"riscontro-origine-flag-uvis.json"
    payload = (json.dumps(output, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()
    if verify:
        assert out.read_bytes() == payload
    else:
        with out.open("xb") as stream:
            stream.write(payload)
    print(payload.decode())

if __name__ == "__main__":
    main()

