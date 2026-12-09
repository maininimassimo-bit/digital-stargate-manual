"""Use the archived FITS triplet and a second process to exercise file custody."""

from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET


MODULES = {
    "tools/scientific_transients/native_read_locks.py": "e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py": "ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/scientific_registry/ingestion_storage.py": "297e21d74630d1b6ba157ea84843e497fab18c16a0a725cee64cfc6d536f29f8",
    "tools/pixinsight/local_pilot/broker.py": "704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}
WITNESS = """
from pathlib import Path
from hashlib import sha256
import json
import sys
rows = []
for name in sys.argv[1:]:
    path = Path(name)
    with path.open('rb') as stream:
        contents = sha256(stream.read()).hexdigest()
    errors = []
    for action in (lambda: path.open('r+b').close(),
                   lambda: path.rename(path.with_suffix('.unexpected')), path.unlink):
        try:
            action()
        except OSError as exc:
            errors.append(exc.winerror or exc.errno)
        else:
            raise AssertionError('Access permitted under held custody')
    rows.append([contents, errors])
print(json.dumps(rows))
"""


def rejects(action, reason):
    try:
        action()
    except ValueError as exc:
        if str(exc) != reason:
            raise
    else:
        raise AssertionError(f"Expected {reason}")


def encode(ns, header, plane):
    pixels = plane.astype("<f4").tobytes()
    root = ET.Element(ns+"xisf", version="1.0")
    image = ET.SubElement(root, ns+"Image", geometry="2046:4094:1", sampleFormat="Float32",
                          colorSpace="Gray", location=f"attachment:0000000000:{len(pixels)}")
    for card in header.cards:
        if card.keyword and card.keyword not in {"COMMENT", "HISTORY", "CONTINUE", "CHECKSUM", "DATASUM"}:
            ET.SubElement(image, ns+"FITSKeyword", name=card.keyword,
                          value=card.image[10:].split(" / ", 1)[0].strip())
    provisional = ET.tostring(root, encoding="utf-8")
    image.set("location", f"attachment:{16+len(provisional):010d}:{len(pixels)}")
    xml = ET.tostring(root, encoding="utf-8")
    if len(provisional) != len(xml):
        raise ValueError("Synthetic XISF header size")
    return b"XISF0100"+struct.pack("<II", len(xml), 0)+xml+pixels


def exercise(archive, temporary):
    from custodia import file_identity
    from passaggio import HeldDecamModelInput
    from verifica_xisf import NS, input_pin, source

    manifest_raw = (archive / "manifest.json").read_bytes()
    if sha256(manifest_raw).hexdigest() != "052d7a2a54a21192ad39914932580b22ee7863e4544b58707e3ee12a4fee548f":
        raise ValueError("Frozen experiment manifest differs")
    manifest = json.loads(manifest_raw)
    cases = [(("Orion", arm), row["name"]) for arm, row in
             (("original", manifest["original"]), *manifest["variants"].items())]
    cases += [(("Orion", None), manifest["original"]["name"]), (("M20", None), "M20-DECam-r-pilot-epoca.fits")]
    results = {}
    for (field, arm), name in cases:
        with TemporaryDirectory(dir=temporary) as work:
            path = Path(work)
            raw = (archive / name).read_bytes()
            header, data = source(field, raw, arm=arm)
            input_path, output_path = path / "input.fits", path / "product.xisf"
            input_path.write_bytes(raw)
            output = encode(NS, header, data)
            output_path.write_bytes(output)
            scope = dict(operation="fixture-operation", request="fixture-request", reservation="fixture-reservation",
                         session=2, field=field, invocation="fixture", inputFitsSha256=input_pin(field, arm),
                         xisfSha256=sha256(output).hexdigest())
            if arm is not None:
                scope["arm"] = arm
            identities = tuple(map(file_identity, (input_path, output_path)))

            def activate(binding):
                return HeldDecamModelInput(scope=binding, source=input_path, product=output_path,
                    identities=identities, assert_admission=lambda candidate: candidate == binding)

            if arm in ("gradientOnly", "gradientAndSources"):
                rejects(lambda: activate(dict(scope, arm="original")), "MGC_HANDOFF_SCOPE")
                rejects(lambda: activate(dict(scope, field="M20")), "MGC_HANDOFF_SCOPE")
                held = activate(scope)

                def crossed(_, binding, proof):
                    return dict(scope=dict(binding, arm="original"), inputReadComplete=True,
                                startOrdinal=5, endOrdinal=6)

                rejects(lambda: held.dispatch(crossed), "MGC_HANDOFF_RESULT")
                rejects(held.close_without_dispatch, "MGC_HANDOFF_EXIT_REQUIRED")
                held.close_after_verified_exit(lambda binding: binding == scope)
            held = activate(scope)

            def acknowledge(_, binding, proof):
                assert binding == scope and proof.get("arm") == arm
                assert proof["samplesCompared"] == 8376324 and proof["wcsKeywordSamples"] == 1089
                assert proof["inputFitsSha256"] == scope["inputFitsSha256"] and proof["pixelValuesEqual"]
                readings = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-S", "-c",
                                      WITNESS, str(input_path), str(output_path)]))
                for (value, errors), key in zip(readings, ("inputFitsSha256", "xisfSha256"), strict=True):
                    assert value == scope[key] and len(errors) == 3 and set(errors) <= {5, 13, 32}
                return dict(scope=binding, inputReadComplete=True, startOrdinal=5, endOrdinal=6)

            assert held.dispatch(acknowledge)["inputReadComplete"]
            held.close_after_verified_exit(lambda binding: binding == scope)
            with output_path.open("r+b"):
                pass
            results[arm or f"legacy-{field}"] = {"fitsSha256": scope["inputFitsSha256"],
                                                  "fullRasterVerified": True, "lockVerified": True}
    return {"cases": results, "wrongArmRefusals": 2, "wrongFieldRefusals": 2, "crossedAcknowledgementsHeld": 2,
            "nativeExecutions": 0, "scientificClosure": False}


def main(output, packages, runtime, archive, temporary):
    runtime = runtime.resolve(strict=True)
    for name, pin in MODULES.items():
        if sha256((runtime / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"Windows custody dependency differs: {name}")
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(runtime), str(packages.resolve(strict=True))]
    result = exercise(archive, temporary)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
