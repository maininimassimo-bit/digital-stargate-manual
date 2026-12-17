"""Replicate historical calibration series 02–09 from their original XISF inputs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

import numpy as np

PINS = {
    "02": ("20261114", "f654273c1894cc73e918047b13b1a481717e13576cfdcad4c2468d4cec5f6d22", 969, "677b75ebe4564ea249b0a372a0a716f3c251188f6f490a6c84a4c92eeedaac61"),
    "03": ("20261114", "20a7630f45873cdc1a30444306fdec023bba65e13f8e70ccc3c1dc962ed49e09", 1029, "aa1778c1187388041c38acdbca9c3ca90524668d54129ab796ca1c1d40268622"),
    "04": ("20261115", "47014ba2941282886933572eeaca0eae1fb43bb14c92b3689c2855bf791c7210", 1085, "807ca45722b11ad6a5bbcd53e9afeaf4098b2a78fdac33143ce87f64e07b5383"),
    "05": ("20261115", "3abbf79c05fef0c354fe033140b9ef75501135e838d5988c52f683f00949c715", 1059, "b4238af16f1a3f8b0705af469bf7302c05c2ddc1bb28bb3e9aae486ce66a72af"),
    "06": ("20261115", "ef668a6098d119d648fd2e86bc9905a737c5fbfa16ada0c201f0c2f8d09fddd5", 1188, "5a24cb791f79a2086c02a918cec70b1b786a309947cf473f39334a232da02579"),
    "07": ("20261115", "c34c63c725d8d3d45622655938dc7c1d90021b67f010be94a4d1f9c14cb9b5f3", 894, "86340ebf3e3a93984496574209c24d932975468a03d348168665398934c9cc83"),
    "08": ("20261115", "fd8f5a28ad1d95e6f425dd2dac521745d9bb12e9849949a894a7576fcc5c8c69", 918, "6e9f0ba5e3653fdcfebb5eff3ed66aca1235c0181aaa35f429f3bc7fd6e15397"),
    "09": ("20261115", "43b2e46954251b0c295c2ee0313289861bee522df587c71914dd86ea959b0cd9", 891, "107c1a364d38701da5b174b023e57a4d0dce82bb7b1e847515424848ba9195fd"),
}
PRIOR = "a1129a649b6d67b6a5c5000d601d4c1dceeca5b13b3d40cef7247a7771f0b316"


def parse(root, number, oracle):
    date, pin, count, dependencies_pin = PINS[number]
    filename = f"bkl051-flat{number}-native-{date}-r1.zip"
    archive = root / "archives" / filename
    with archive.open("rb") as file:
        assert hashlib.file_digest(file, "sha256").hexdigest() == pin
        file.seek(0)
        with ZipFile(file) as bundle:
            members = bundle.namelist()
            assert len(members) == len(set(members)) == count
            wanted = "completed-gate/ARCHIVE-EXTERNAL-DEPENDENCIES.json"
            dependencies = json.loads(oracle["check"](bundle.read(wanted), dependencies_pin))
            report_path, = [name for name in members if "/native-supervision/" in name
                             and name.endswith("/calibration-full-pixel-check.json")]
            report = json.loads(bundle.read(report_path))
            operation = report_path.split("/")[-2]
            results = {}
            map_pins = {}
            for m in report["mapPins"]:
                name = m["path"].split("/")[-1]
                kind = name.removeprefix("group-0-").removesuffix(".xisf")
                head = "native-bundle/run/"
                payload = oracle["check"](bundle.read(f"{head}native-work/{operation}/{name}"), m["sha256"])
                same = oracle["check"](bundle.read(f"{head}native-retained/{operation}/work/{name}"), m["sha256"])
                assert payload == same and len(payload) == m["byteLength"]
                results[kind], _ = oracle["decode"](payload, "Float64")
                map_pins[kind] = m["sha256"]
    return filename, dependencies, report, results, map_pins


def original_frames(dependencies, report, oracle):
    indexed = {item["inputRef"]: item for item in dependencies["originalAstronomicalSources"]}
    frames, pins = [], []
    ordered = report["descriptiveTrends"]["frames"]
    descriptors = report["calibrationPayloadDescriptors"]
    assert len(ordered) == report["inputFrames"] == len(indexed) == len(descriptors)
    for row, descriptor in zip(ordered, descriptors, strict=True):
        item = indexed[row["inputRef"]]
        raw = oracle["check"](Path(item["path"]).read_bytes(), item["sha256"])
        x, attachment = oracle["decode"](raw, "UInt16")
        assert len(raw) == item["byteLength"]
        assert attachment == (item["attachmentOffset"], item["attachmentByteLength"])
        pixels = hashlib.sha256(x).hexdigest()
        assert pixels == descriptor["payloadSha256"]
        frames.append(x)
        pins.append(dict(inputRef=item["inputRef"], sha256=item["sha256"], payloadSha256=pixels))
    return frames, pins


def compare(frames, native, oracle):
    size = oracle["PIXELS"]
    maximum = oracle["MAX_ADU"]
    n = len(frames)
    stats = {kind: Counter() for kind in native}
    welford_matches = Counter()
    for lo in range(0, size, 262144):
        hi = min(lo + 262144, size)
        raw = np.stack([array[lo:hi] for array in frames]).astype(np.int64)
        total = raw.sum(axis=0)
        numerator = n*(raw*raw).sum(axis=0)-total*total
        assert np.all(numerator >= 0)
        assert np.all(numerator < 2**53)
        assert n*(n-1)*maximum**2 < 2**53
        rational = {"mean": total/(n*maximum),
                    "variance": numerator/(n*(n-1)*maximum**2)}
        local_mean, m2 = np.zeros(hi-lo), np.zeros(hi-lo)
        for t, frame in enumerate(raw * (1.0/maximum), 1):
            delta = frame - local_mean
            local_mean += delta/t
            m2 += delta*(frame-local_mean)
        sequential = {"mean": local_mean, "variance": m2/(n-1)}
        for name in native:
            m = native[name][lo:hi]
            oracle["compare"](m, rational[name], stats[name])
            welford_matches[name] += int(np.count_nonzero(m == sequential[name]))
    for kind in stats:
        stats[kind]["pixelsCompared"] = size
        stats[kind]["welfordBitEqual"] = welford_matches[kind]
    return stats


def main(root, dest):
    script = root / "work/BKL051-F06-ricostruzione-mappe-interi-20261206/verifica.py"
    assert hashlib.sha256(script.read_bytes()).hexdigest() == PRIOR
    oracle = runpy.run_path(str(script))
    cases = []
    for number in PINS:
        filename, dependencies, report, native, map_pins = parse(root, number, oracle)
        frames, input_pins = original_frames(dependencies, report, oracle)
        stats = compare(frames, native, oracle)
        cases.append(dict(series=number, archive=filename, archiveSha256=PINS[number][1],
                          dependencyManifestSha256=PINS[number][3],
                          historicalReportedScientificAcceptance=report["scientificAcceptance"],
                          originalInputs=input_pins, mapSha256=map_pins, maps=stats))
        print(number, len(frames), {k:v["welfordBitEqual"] for k,v in stats.items()}, flush=True)
    total = sum(v["pixelsCompared"] for case in cases for v in case["maps"].values())
    exact = sum(v["welfordBitEqual"] for case in cases for v in case["maps"].values())
    result = dict(schema="BKL051_CALIBRATION_02_TO_09_ARCHIVED_MAP_REPLAY_V1",
                  upstreamVerifierSha256=PRIOR, replayedSeries=len(cases), mapValuesCompared=total,
                  mapValuesBitEqual=exact, inputFrames=sum(len(c["originalInputs"]) for c in cases),
                  nativeExecution=False, scientificAcceptance=False, series=cases)
    with dest.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
