"""Normalize and seal fixture PJSR output under a single R4 request."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import ModuleType


def pinned(path, pin, name):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{name.upper()}_PIN_MISMATCH")
    module = ModuleType(name)
    exec(compile(raw, name, "exec"), module.__dict__)
    return module


def main(root, raw, output, evidence):
    normalizer = pinned(root/"BKL046-BN-reperti-PJSR-v610/normalizza.py",
                        "0b924c16c409ba8907334de94a95dda17041b5a15da6bce4c872b72b6431a7e6", "normalizer")
    binder = normalizer.load(root/"BKL046-BN-custodia-candidata-v595/riconcilia.py",normalizer.BINDER,"binder")
    classifier = normalizer.load(root/"BKL046-BN-verifica-campioni-v593/verifica.py",normalizer.CLASSIFIER,"classifier")
    sealer = normalizer.load(root/"BKL046-BN-XISF-R4-v607/sigilla.py",normalizer.SEALER,"sealer")
    matrix_bytes = binder.read(raw/"matrix.json",128<<10)
    if binder.digest(matrix_bytes) != normalizer.MATRIX:
        raise ValueError("PJSR_MATRIX_CHANGED")
    matrix = classifier.decode(matrix_bytes)
    message = classifier.decode(sys.stdin.buffer.read(8193))
    if set(message) != {"scope", "child", "staged"}:
        raise ValueError("PJSR_FIXTURE_FRAME_MISMATCH")
    scope, child, staged = (message[key] for key in ("scope", "child", "staged"))
    if binder.digest(matrix_bytes) != staged["matrix.json"] or child["parentPid"] != scope["pid"]:
        raise ValueError("PJSR_FIXTURE_PARENT_MISMATCH")
    authority = {"bindingSha256":staged["admission-binding.json"],"sourceSha256":staged["capture-entry.js"],
                 "parent":{k:scope[k] for k in ("pid","creationFiletime")},
                 "child":{k:child[k] for k in ("pid","creationFiletime")}}
    ctx, marker, rows, images, pins = normalizer.bridge(binder,classifier.decode,matrix,"fixture",authority,raw)
    if any(ctx[key] != scope[key] for key in ("operation","reservation","requestSha256")):
        raise ValueError("PJSR_RESERVATION_MISMATCH")
    window = pinned(Path(__file__).with_name("verifica-finestra.py"),
                    "cc61436aeebd2f66a2c2a6132a2cd08a66538829eb208c626cb03ddc03fb0e48","window")
    close_report = window.verify(root,binder.read,classifier.decode,scope,child,staged,raw,evidence,"windows-observer")
    output.mkdir()
    items = {"marker.json":binder.encode(marker)}
    items.update({name+".json":data for name,data in rows.items()})
    items.update({name+".xisf":data for name,data in images.items()})
    for name,data in items.items():
        with (output/name).open("xb") as file:
            file.write(data)
    verifier = sealer.module("bn_xisf",sealer.pinned(root,"xisf","BKL046-BN-XISF-v606/verifica-xisf.py"))
    runtime = verifier.load_runtime(root/"BKL046-BN-XISF-v606/runtime")
    report = sealer.seal(binder,classifier.__dict__,matrix,ctx,output,verifier,runtime)
    if report["verifiedXisfCount"] != 24 or report["completedCaseRecords"] != 24:
        raise ValueError("PJSR_INCOMPLETE_CUSTODY")
    report.update(rawSha256=pins, requestSha256=ctx["requestSha256"], window=close_report)
    data = binder.encode(report)
    receipt = output.with_name(output.name+"-custody.json")
    with receipt.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    if binder.read(receipt,64<<10) != data:
        raise OSError("PJSR_CUSTODY_READBACK_MISMATCH")
    print(json.dumps({**report, "archiveSha256":binder.digest(data)}))


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
