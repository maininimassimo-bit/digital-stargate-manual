"""Verify archived native Float64 output and compare methods by matched field."""
from collections import Counter, defaultdict
from hashlib import file_digest, sha256
import json
from math import fsum, sqrt
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

SERIES = (
    ("noise", "LocalNormalization-rumore",
     "d483d6d22ceae4933cc26bcc14dadabd2d93275152c4aeec92c193cc91da9f6c",
     "Indice-campi-rumore-v1.json", 2656, 78),
    ("photon", "LN-fotonico",
     "6b65933602fee0c7415a96b9b5fd6a0df9b2b98e11d7ebddbfb36f6244b7dd25",
     "Indice-coppie-fotoniche-v1.json", 2896, 0),
)
SIZE = 256 * 256
SAMPLES = struct.Struct(f"<{SIZE}d")


def normalize(path):
    return path.replace(chr(92), "/")


def attachment(raw):
    magic, length, reserved = struct.unpack_from("<8sII", raw)
    assert magic == b"XISF0100" and reserved == 0 and 16 + length <= len(raw)
    xml = ElementTree.fromstring(raw[16:16 + length])
    image, = (node for node in xml if node.tag.rsplit("}", 1)[-1] == "Image")
    mode, offset, count = image.attrib["location"].split(":")
    offset, count = int(offset), int(count)
    assert mode == "attachment" and "compression" not in image.attrib
    assert image.attrib["sampleFormat"] == "Float64" and image.attrib["geometry"] == "256:256:1"
    assert image.get("byteOrder", "little") == "little"
    assert count == SAMPLES.size and 16 + length <= offset <= len(raw) - count
    return raw[offset:offset + count]


def paired_summary(pairs):
    groups = defaultdict(list)
    for (split, regime, _), methods in pairs.items():
        assert set(methods) == {"psf", "multiscale"}
        groups[(split, regime)].append((methods["psf"], methods["multiscale"]))
    results = []
    for (split, regime), rows in sorted(groups.items()):
        counts = Counter((a[0], b[0]) for a, b in rows)
        deltas = [a[1] - b[1] for a, b in rows if a[0] and b[0]]
        results.append({
            "split": split, "regime": regime, "fields": len(rows),
            "bothSuccessful": counts[True, True], "onlyPsf": counts[True, False],
            "onlyMultiscale": counts[False, True], "neither": counts[False, False],
            "pairedFluxDifferenceRms": sqrt(fsum(d*d for d in deltas)/len(deltas)) if deltas else None,
        })
    return results


def replay(root, definition):
    kind, stem, pin, field_name, expected_count, expected_failed = definition
    path = root / f"local-normalization-{kind}-analysis-v1" / f"Prove-{stem}-v1.zip"
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pin, path.name
    manifest_name = f"Archivio-{stem}-v1.json"
    study_name = f"Studio-{stem}-v1.json"
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read(manifest_name))["artifacts"]
        by_source = {normalize(row["source"]): row for row in manifest}
        names = {row["archivePath"] for row in manifest}
        assert len(manifest) == len(by_source) == len(names) == expected_count
        assert names | {manifest_name, study_name} == set(archive.namelist())
        assert len(archive.namelist()) == len(names) + 2
        seen = set()

        def read(source):
            row = by_source[normalize(source)]
            name = row["archivePath"]
            data = archive.read(name)
            assert sha256(data).hexdigest() == row["sha256"], name
            seen.add(name)
            return data

        def named(leaf):
            source, = (source for source in by_source if source.rsplit("/", 1)[-1] == leaf)
            return json.loads(read(source))

        receipt = named("receipt.json")
        assert receipt["build"] == 1706 and len(receipt["cases"]) == 480
        assert named("terminal.json")["exitCode"] == 0
        fields = {row["fieldID"]: row for row in named(field_name)["fields"]}
        assert len(fields) == 240
        weights = named("reference.json")["apertureWeights"]
        assert len(weights) == SIZE
        pairs = defaultdict(dict)
        cases_seen = set()
        failures = 0
        for case in receipt["cases"]:
            ident = case["caseID"]
            assert ident not in cases_seen
            cases_seen.add(ident)
            assert case["status"] == "OBSERVED" and case["saved"] and case["inputPixelsMatch"], ident
            assert case["referenceDifference"] == case["reopenDifference"] == 0, ident
            assert case["geometry"] == {"width": 256, "height": 256, "channels": 1, "bits": 64}, ident
            raw = attachment(read(case["xisfFile"]))
            native_export = json.loads(read(case["pixelsFile"]))
            assert raw == SAMPLES.pack(*native_export), ident
            flux = fsum(a*b for a, b in zip(weights, SAMPLES.unpack(raw), strict=True))
            assert abs(flux - case["apertureFlux"]) <= 1e-11, ident
            success = case["executeReturned"]
            assert type(success) is bool
            field = fields[case["fieldID"]]
            if not success:
                target = json.loads(read(field["inputFile"]))["targetPixels"]
                assert raw == SAMPLES.pack(*target), ident
                failures += 1
            regime = str(case["noiseSigma"]) if kind == "noise" else case["regime"]
            key = (case["split"], regime, case["fieldID"])
            assert case["method"] not in pairs[key], ident
            pairs[key][case["method"]] = (success, flux)
        assert len(pairs) == 240 and len({key[2] for key in pairs}) == 240
        assert failures == expected_failed
        for source, row in by_source.items():
            if row["archivePath"] not in seen:
                read(source)
        assert seen == names
    return {
        "series": kind, "archiveSha256": pin, "manifestMembersVerified": len(seen),
        "nativeBuild": receipt["build"], "nativeOutputsBitExact": len(cases_seen),
        "samplesBitExact": len(cases_seen) * SIZE, "apertureFluxRecomputed": len(cases_seen),
        "failedReturnsPreservingTargetBitExact": failures, "matchedFields": len(pairs),
        "pairGroups": paired_summary(pairs),
    }


if __name__ == "__main__":
    root, output = map(Path, sys.argv[1:])
    reports = []
    for definition in SERIES:
        result = replay(root, definition)
        reports.append(result)
        print(result["series"], result["nativeOutputsBitExact"], flush=True)
    data = {"historicalArchivalReplay": True, "newNativeRuns": 0, "series": reports}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(data, indent=2) + "\n")
