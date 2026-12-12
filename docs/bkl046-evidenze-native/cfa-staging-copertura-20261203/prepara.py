import argparse
import hashlib
import io
import itertools
import json
from pathlib import Path
import stat
import tempfile
import xml.etree.ElementTree as ET
import zipfile


BASE = "195cea2c9a9d71601e2f8af49e9a799b4a8a3e5baf0d8609d73df84466aa3e11"
MASKS = "822f4a3fcb57cc2ccff64c6261d8b6e0d424aab3089f58c68c6b7a21e1d50254"
COMPARATOR = "26c7a2c844cb03f258e44c6dca7cdd94f15f4089cd9545644a4c3c708c143649"
PATTERNS = ("RGGB", "GRBG", "GBRG", "BGGR")
ARMS = ("distinct", "repeated", "weighted", "matching", "nonmatching")
NS = "http://www.pixinsight.com/xdrz"
ET.register_namespace("", NS)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read_ordinary(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError(f"Not an ordinary file: {path}")
    return path.read_bytes()


def archive(path, wanted):
    raw = read_ordinary(path)
    if sha(raw) != wanted:
        raise ValueError(f"Wrong archive digest: {path.name}")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(set(z.namelist())) != len(z.namelist()):
            raise ValueError("Duplicate archive members")
        return {member: z.read(member) for member in z.namelist()}


def build_stage(base_path, masks_path, root):
    root = root.absolute()
    if root.parent.resolve(strict=True) != root.parent or root.exists():
        raise ValueError("Stage must be new with a canonical parent")
    base = archive(base_path, BASE)
    masks = archive(masks_path, MASKS)
    base_manifest = json.loads(base.pop("manifest.json"))
    mask_manifest = json.loads(masks.pop("manifest.json"))
    if mask_manifest["baseArchiveSha256"] != BASE:
        raise ValueError("Masks do not belong to the base archive")
    if set(base) != set(base_manifest["files"]):
        raise ValueError("Base inventory differs")
    if set(masks) != {entry["file"] for entry in mask_manifest["entries"]}:
        raise ValueError("Mask inventory differs")
    for name, raw in base.items():
        if sha(raw) != base_manifest["files"][name]:
            raise ValueError("Base member differs")
    for entry in mask_manifest["entries"]:
        if sha(masks[entry["file"]]) != entry["sha256"] or sha(base[entry["replaces"]]) != entry["sourceSha256"]:
            raise ValueError("Mask or unmasked reference differs")

    images = {f"{pattern}/frame-{frame:02d}-{kind}.fits"
              for pattern, frame, kind in itertools.product(PATTERNS, range(16), ("rgb","cfa"))}
    raw_xdrz = set(base) - images - {"reference.json"}
    wanted_xdrz = {f"{pattern}/frame-{frame:02d}-{arm}.xdrz"
                   for pattern, frame, arm in itertools.product(PATTERNS, range(16), ARMS[:3])}
    wanted_masks = {f"{p}/frame-00-weighted-{arm}.xdrz" for p, arm in itertools.product(PATTERNS, ARMS[3:])}
    if not images <= set(base) or raw_xdrz != wanted_xdrz or set(masks) != wanted_masks:
        raise ValueError("Unexpected staged inventory")
    contents = {name:base[name] for name in sorted(images)}
    contents["reference.json"] = base["reference.json"]
    for name in sorted(wanted_xdrz | wanted_masks):
        original = (base if name in base else masks)[name]
        tree = ET.fromstring(original)
        pattern, leaf = name.split("/")
        stem = leaf[:8]
        for tag, kind in (("SourceImage","rgb"), ("CFASourceImage","cfa")):
            child = tree.find(f"{{{NS}}}{tag}")
            token = f"{stem}-{kind}.fits"
            if child is None or child.text != token or f"{pattern}/{token}" not in images:
                raise ValueError("XDRZ source binding is invalid")
            if kind == "cfa" and child.attrib.get("pattern") != pattern:
                raise ValueError("XDRZ Bayer pattern is invalid")
            child.text = (root / pattern / token).as_posix()
        contents[name] = ET.tostring(tree, encoding="utf-8", xml_declaration=True)

    cases = []
    for pattern, arm in itertools.product(PATTERNS, ARMS):
        suffix = "weighted" if arm in ARMS[3:] else arm
        names = [f"{pattern}/frame-{i:02d}-{suffix}.xdrz" for i in range(16)]
        if arm in ARMS[3:]:
            names[0] = f"{pattern}/frame-00-weighted-{arm}.xdrz"
        if len(set(names)) != 16 or not set(names) <= set(contents):
            raise ValueError("Execution case membership differs")
        cases.append(dict(pattern=pattern, arm=arm, sidecars=names))
    manifest = dict(schema="BKL046_CFA_SQUARE_DROP_STAGING_V1", referenceArchiveSha256=BASE,
                    maskArchiveSha256=MASKS, comparatorSha256=COMPARATOR,
                    stageRoot=root.as_posix(), cases=cases,
                    sha256={name:sha(raw) for name,raw in contents.items()},
                    admissionRequested=False, pixInsightStarted=False)
    contents["stage-manifest.json"] = encode(manifest)
    root.mkdir(exist_ok=False)
    for name, raw in contents.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as file:
            file.write(raw)

    for name, raw in contents.items():
        disk = read_ordinary(root / name)
        if sha(disk) != sha(raw):
            raise ValueError("Stage bytes differ")
        if name.endswith(".xdrz"):
            xdrz = ET.fromstring(disk)
            for tag in ("CFASourceImage","SourceImage"):
                image = Path(xdrz.findtext(f"{{{NS}}}{tag}"))
                relative = image.relative_to(root).as_posix()
                if relative not in images or sha(read_ordinary(image)) != manifest["sha256"][relative]:
                    raise ValueError("Readback image binding differs")
    return dict(cases=len(cases), fits=len(images), xdrz=len(wanted_xdrz)+len(wanted_masks),
                stageManifestSha256=sha(contents["stage-manifest.json"]))


def self_test(base, masks):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        stage = root/"proof"
        result = build_stage(base, masks, stage)
        corrupted = root/"altered.zip"
        corrupted.write_bytes(read_ordinary(masks)+b"extra")
        for a,b,out,expected in ((base,corrupted,root/"rejected","Wrong archive digest"),
                                 (base,masks,stage,"Stage must be new"),
                                 (base,masks,root/"absent"/"rejected","FileNotFoundError")):
            try:
                build_stage(a,b,out)
            except (ValueError, FileNotFoundError) as error:
                if not (str(error).startswith(expected) or type(error).__name__==expected):
                    raise
            else:
                raise ValueError("Negative staging case passed")
        del result["stageManifestSha256"]
        result["negativeControls"] = 3
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base",type=Path)
    parser.add_argument("masks",type=Path)
    parser.add_argument("report",type=Path)
    parser.add_argument("--stage",type=Path)
    args = parser.parse_args()
    result = build_stage(args.base,args.masks,args.stage) if args.stage else self_test(args.base,args.masks)
    result.update(admissionRequested=False,pixInsightStarted=False)
    with args.report.open("xb") as stream:
        stream.write(encode(result))


if __name__=="__main__":
    main()
