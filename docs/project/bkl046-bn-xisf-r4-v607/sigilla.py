"""Verify captured BN artifacts before a coordinator release."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

PINS = {
    "binder": "aba06ad6ae7b458f044f038a51909d0fc420907166d228a23d98f49a68d4c769",
    "classifier": "f455520f5b92d5576a2a11fef5ce8a2dc64f261d9d8dcf1da3bb27440ba1d9cf",
    "matrix": "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144",
    "fixture": "f6fedba52a3c4ed3961f576fb1963456c6c077cfe18f520a2b0ee6e11d221c52",
    "xisf": "e3ea95e48c4fddb1119adbfed42d496f1e228cc56e61e3339b05b8b7774f4955",
    "xisf_report": "5c3b4a8c81c861a05d0b3a158813043147cdb378838cfa1c9bb4221157be5e78",
}

def pinned(root, key, relative):
    raw = (root / relative).read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"{key.upper()}_PIN_MISMATCH")
    return raw

def module(name, raw):
    result = ModuleType(name)
    exec(compile(raw, name, "exec"), result.__dict__)
    return result

def identity(row):
    return {name: row[name] for name in ("pid", "creationFiletime")}

def context(binder, kind, scope, child):
    return {
        "schema": "BKL046-BN-binding-candidate-v1", "kind": kind, "milestone": "BKL-046",
        **{name: scope[name] for name in ("operation", "reservation", "requestSha256")},
        "matrixSha256": binder.MATRIX_PIN, "captureCodeSha256": binder.CAPTURE_PIN,
        "originalParent": identity(scope), "pixinsight": identity(child),
    }

def create_fixture(binder, decode, root, capture, ctx, variant, runtime):
    package = root/"BKL046-BN-XISF-v606"
    pins = {item["case"]: item["fileSha256"] for item in decode(
        pinned(root,"xisf_report","BKL046-BN-XISF-v606/riscontro.json"))["cases"]}
    np, XISF = runtime
    fixture = decode(pinned(root,"fixture","BKL046-BN-cattura-candidata-v594/fixture/strict.json"))
    if fixture["kind"] != "fixture" or ctx["kind"] != "fixture":
        raise ValueError("FIXTURE_KIND_REQUIRED")
    capture.mkdir()
    marker = {key: ctx[key] for key in ("operation", "reservation", "pixinsight", "kind")}
    marker.update(bindingSha256=binder.digest(binder.encode(ctx)), reportedBuild=fixture["reportedBuild"])
    (capture/"marker.json").write_bytes(binder.encode(marker))
    selected = fixture["rows"][:1] if variant == "partial" else fixture["rows"]
    for row in selected:
        cid = row["id"]
        target = capture/(cid+".xisf")
        raw = binder.read(package/"fixtures"/(cid+".xisf"),8<<20)
        if binder.digest(raw) != pins[cid]:
            raise ValueError("XISF_FIXTURE_PIN_MISMATCH")
        if variant == "altered-pixel-with-valid-hash" and row is selected[0]:
            rgb = np.asarray(row["reopenedTarget"],dtype=f"f{row['targetBits']//8}").reshape(3,8,8)
            rgb[0,0,0] = np.nextafter(rgb[0,0,0],np.asarray(1,dtype=rgb.dtype))
            XISF.write(str(target),rgb,creator_app="BKL046 fixture with one changed ULP",
                       codec="zlib",pixel_storage="Planar")
            raw = binder.read(target,8<<20)
        else:
            target.write_bytes(raw)
        record = {"bindingSha256": marker["bindingSha256"], "pixinsight": ctx["pixinsight"],
                  "imageSha256": binder.digest(raw), "case": row}
        (capture/(cid+".json")).write_bytes(binder.encode(record))
    if variant == "altered-artifact":
        file = capture / (selected[0]["id"]+".xisf")
        file.write_bytes(file.read_bytes()+b"changed")

def seal(binder, classifier, matrix, ctx, capture, verifier, runtime):
    rows, images = {}, {}
    decode = classifier["decode"]
    marker = decode(binder.read(capture/"marker.json",8<<10))
    for file in capture.iterdir():
        if file.name == "marker.json":
            continue
        if file.suffix == ".json" and len(rows) < len(matrix["cases"]):
            rows[file.stem] = binder.read(file,64<<10)
        elif file.suffix == ".xisf" and len(images) < len(matrix["cases"]):
            images[file.stem] = binder.read(file,8<<20)
        else:
            raise ValueError("UNEXPECTED_CAPTURE_ARTIFACT")
    report = binder.assemble(matrix,classifier,ctx,marker,rows,images)
    checked = {}
    for cid, raw in images.items():
        if cid not in rows:
            continue
        row = decode(rows[cid])["case"]
        checked[cid] = verifier.verify_saved(raw,row,runtime)
        if checked[cid]["fileSha256"] != report["imageSha256"][cid]:
            raise ValueError("XISF_VERIFICATION_DIGEST_MISMATCH")
    return {**report,"verifiedXisfCount":len(checked),"xisfVerification":checked}

def main(mode, root_arg, capture_arg, *options):
    root, capture = Path(root_arg), Path(capture_arg)
    binder = module("bn_binder",pinned(root,"binder","BKL046-BN-custodia-candidata-v595/riconcilia.py"))
    classifier = module("bn_classifier",pinned(root,"classifier","BKL046-BN-verifica-campioni-v593/verifica.py")).__dict__
    decode = classifier["decode"]
    matrix = decode(pinned(root,"matrix","BKL046-BN-passaggio-build-v592/matrice-prova.json"))
    verifier = module("bn_xisf",pinned(root,"xisf","BKL046-BN-XISF-v606/verifica-xisf.py"))
    runtime = verifier.load_runtime(root/"BKL046-BN-XISF-v606"/"runtime")
    message = decode(sys.stdin.buffer.read(32769))
    if set(message) != {"scope", "child"}:
        raise ValueError("INVALID_SCOPE_FRAME")
    kind = "fixture" if mode == "fixture" else "observed-candidate"
    ctx = context(binder,kind,message["scope"],message["child"])
    if mode == "fixture" and len(options) == 1:
        create_fixture(binder,decode,root,capture,ctx,options[0],runtime)
    elif mode != "verify" or options:
        raise ValueError("UNKNOWN_MODE")
    report = seal(binder,classifier,matrix,ctx,capture,verifier,runtime)
    raw = binder.encode(report)
    with capture.with_name(capture.name+"-custody.json").open("xb") as file:
        file.write(raw)
    if binder.read(capture.with_name(capture.name+"-custody.json"),64<<10) != raw:
        raise IOError("CUSTODY_READBACK_MISMATCH")
    print(json.dumps({**report, "requestSha256":ctx["requestSha256"],
                      "archiveSha256":binder.digest(raw)}))

if __name__ == "__main__":
    main(*sys.argv[1:])
