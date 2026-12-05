"""Apply the frozen SNR cut to the UVIS2 support and count it by original exposure."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
PREVIOUS = HERE.parent / "BKL046-F656N-SN1987A-supporto-distinto-20261205"
SOURCE_PIN = "8bf08d1b360053de5069acd96b488e65041c8b38eb9aa382d104a9daf6a9766e"
SUPPORT_PIN = "08e3a6b0ec7f2e976f81ce0cd1ae277fb6c746b5b72785615f9b1c7b29ca8bcc"
from hashlib import sha256


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    runtime, output = sys.argv[1:]
    source_path = PREVIOUS / "verifica-supporto.py"
    source = pinned(source_path, SOURCE_PIN).decode()
    prior = json.loads(pinned(PREVIOUS / "riscontro-UVIS2-a.json", SUPPORT_PIN))
    old = "            observed.append(groups)"
    if source.count(old) != 1:
        raise ValueError("Source trace anchor differs")
    source = source.replace(old, '            snr_probe(loc, groups)\n' + old, 1)
    captured = []
    profiles = {}

    def snr_probe(loc, groups):
        def passes(row):
            return "stamp" in row and row["variance"] > 0 and row["rate"] / row["variance"] ** .5 >= 20
        a, b = loc["a"], loc["b"]
        key_for = {str(sid): sid for sid in a.keys() & b.keys()}
        captured.append({sid for sid in groups[1]
                         if passes(a[key_for[sid]][3]) and passes(b[key_for[sid]][3])})
        split = loc["p"]["split"]
        for key, cat in ((loc["left"], a), (loc["right"], b)):
            if key in profiles:
                raise ValueError("Exposure repeated")
            per_group = [[] for _ in range(3)]
            for sid, entry in cat.items():
                row = entry[3]
                if passes(row):
                    per_group[split(row["xy"])].append(str(sid))
            profiles[key] = per_group

    scope = dict(__file__=str(source_path), __name__="sn1987a_profile_snr_probe", snr_probe=snr_probe)
    exec(compile(source, str(source_path), "exec"), scope)
    captures = [scope["group_sets"](folder, pin, 2, runtime, expected)
                for (folder, pin), expected in zip(scope["CASES"], scope["EXPECTED"][2], strict=True)]
    left, right = (capture[0] for capture in captures)
    first, second = ({sid: i for i, ids in enumerate(side) for sid in ids} for side in (left, right))
    moved = {sid for sid in first.keys() & second.keys() if first[sid] != second[sid]}
    counts = [len((a | b) - moved) for a, b in zip(left, right, strict=True)]
    if counts != prior["uniquePerGroup"] or [capture[1] for capture in captures] != prior["pairReportSha256"]:
        raise ValueError("Photometric support scope differs")
    strict_pair_union = set.union(*captured) - moved
    per_frame = {key: [len(items) for items in groups] for key, groups in profiles.items()}
    solo_training = {sid for groups in profiles.values() for sid in groups[1]}
    solo_elsewhere = {sid for groups in profiles.values() for index in (0, 2) for sid in groups[index]}
    clean = solo_training - solo_elsewhere
    per_frame_clean_training = {key: len(set(groups[1]) & clean) for key, groups in profiles.items()}
    report = dict(schema="BKL046_SN1987A_F656N_UVIS2_PROFILE_SNR20_V1", supportBeforeSnrSha256=SUPPORT_PIN,
                  threshold=20, individualPairTrainingCounts=list(map(len, captured)),
                  distinctPairTrainingCount=len(strict_pair_union), individualExposureGroupCounts=per_frame,
                  individualExposureTrainingCountsWithConsistentGroup=per_frame_clean_training,
                  starsChangingTrainingMembership=len(solo_training & solo_elsewhere),
                  exposuresReachingProfileThreshold=sum(n >= 20 for n in per_frame_clean_training.values()),
                  pooledPhotometryPerformed=False, scientificClosures=0)
    with Path(output).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()