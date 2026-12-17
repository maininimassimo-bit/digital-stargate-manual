"""Bind BackgroundNeutralization artifact bytes to one reviewed request and process.

The binder has no spawn or R4 access. Only the external coordinator client can
supply authoritative context and validate admission and Win32 process identity.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import stat
from uuid import UUID

MATRIX_PIN = "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144"
CLASSIFIER_PIN = "f455520f5b92d5576a2a11fef5ce8a2dc64f261d9d8dcf1da3bb27440ba1d9cf"
CAPTURE_PIN = "24f115479aed2812437d5148824090f680d482b6a95a98b62fd4defe5f034ee2"


def require(condition,message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,limit):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info,"st_file_attributes",0)&0x400,"Non-ordinary input file")
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    require(0<len(raw)<=limit,"Unexpected input size")
    return raw


def encode(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def identity(row):
    require(set(row)=={"pid","creationFiletime"} and type(row["pid"])==int and row["pid"]>0
            and isinstance(row["creationFiletime"],str)
            and re.fullmatch(r"[1-9][0-9]{0,18}",row["creationFiletime"]) is not None,"Invalid process identity")
    return row


def binding(ctx):
    required = {"schema","kind","milestone","operation","reservation","requestSha256",
                "matrixSha256","captureCodeSha256","originalParent","pixinsight"}
    require(set(ctx)==required and ctx["schema"]=="BKL046-BN-binding-candidate-v1"
            and ctx["kind"] in ("fixture","observed-candidate") and ctx["milestone"]=="BKL-046",
            "Wrong binding schema or milestone")
    require(re.fullmatch(r"[a-f0-9]{32}",ctx["operation"]) is not None,"Invalid operation")
    require(str(UUID(ctx["reservation"]))==ctx["reservation"],"Invalid reservation")
    require(re.fullmatch(r"[a-f0-9]{64}",ctx["requestSha256"]) is not None,"Invalid request digest")
    require(ctx["matrixSha256"]==MATRIX_PIN and ctx["captureCodeSha256"]==CAPTURE_PIN,"Input pins differ")
    parent,pi = identity(ctx["originalParent"]),identity(ctx["pixinsight"])
    require(parent["pid"]!=pi["pid"] and int(parent["creationFiletime"])<=int(pi["creationFiletime"]),
            "Process identity or creation order differs")
    return ctx


def assemble(matrix,classifier,ctx,marker,rows,images):
    expect = binding(ctx)
    digest_context = digest(encode(expect))
    require(marker=={"bindingSha256":digest_context,"operation":expect["operation"],
                     "reservation":expect["reservation"],"pixinsight":expect["pixinsight"],
                     "kind":expect["kind"],"reportedBuild":matrix["targetBuildToVerifyAtRuntime"]},
            "Capture marker differs from reviewed context")
    ids = [r["id"] for r in matrix["cases"]]
    require(set(rows)<=set(ids) and set(images)<=set(ids),"Unexpected case output")
    require(set(rows)==set(ids[:len(rows)]),"Case prefix is incomplete or reordered")
    outcomes = []
    for cid in ids[:len(rows)]:
        item = classifier["decode"](rows[cid])
        require(set(item)=={"bindingSha256","pixinsight","imageSha256","case"}
                and item["bindingSha256"]==digest_context and item["pixinsight"]==expect["pixinsight"],
                "Case belongs to another capture")
        row = item["case"]
        require(row.get("id")==cid and type(row.get("processReturned")) is bool,
                "Case name or return does not match")
        image_pin = digest(images[cid]) if cid in images else None
        require(item["imageSha256"]==image_pin and (image_pin is not None)==row["processReturned"],
                "Case image pin differs")
        outcomes.append(row)
    required_images = {row["id"] for row in outcomes if row["processReturned"]}
    require(required_images<=images.keys(),"A successful case lacks its image")
    orphan = set(images)-required_images
    if orphan:
        require(len(rows)<len(ids) and orphan=={ids[len(rows)]},"Unexpected partial image")
    require(all(raw.startswith(b"XISF0100") for raw in images.values()),"Unexpected image signature")
    report = {"schema":"BKL046-BN-bound-artifacts-v1","bindingSha256":digest_context,
              "kind":expect["kind"],"operation":expect["operation"],"reservation":expect["reservation"],
              "originalParent":expect["originalParent"],"pixinsight":expect["pixinsight"],
              "scope":"STRUCTURAL_MATCH_ONLY_EXTERNAL_R4_AND_WIN32_VERIFICATION_REQUIRED",
              "matrixSha256":MATRIX_PIN,"completedCaseRecords":len(rows),
              "orphanImageCase":next(iter(orphan),None),
              "caseSha256":{cid:digest(rows[cid]) for cid in ids if cid in rows},
              "imageSha256":{cid:digest(images[cid]) for cid in ids if cid in images},
              "completedMatrix":len(rows)==len(ids),"nativeAdmissionVerified":False}
    if report["completedMatrix"]:
        capture = {"schema":"BKL046-BN-captured-pixels-v1","kind":expect["kind"],
                   "matrixSha256":MATRIX_PIN,"reportedBuild":marker["reportedBuild"],"rows":outcomes}
        classification = classifier["classify"](matrix,capture)
        report["classification"] = classification["counts"]
        report["classificationSha256"] = digest(encode(classification))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix",type=Path,required=True)
    parser.add_argument("--classifier",type=Path,required=True)
    parser.add_argument("--context",type=Path,required=True)
    parser.add_argument("--capture",type=Path,required=True)
    args = parser.parse_args()
    require(digest(read(args.classifier,64<<10))==CLASSIFIER_PIN,"Classifier pin differs")
    classifier = runpy.run_path(str(args.classifier))
    matrix_raw = read(args.matrix,128<<10)
    require(digest(matrix_raw)==MATRIX_PIN,"Matrix pin differs")
    matrix = classifier["decode"](matrix_raw)
    ctx = classifier["decode"](read(args.context,8<<10))
    marker = classifier["decode"](read(args.capture/"marker.json",8<<10))
    rows,images = {},{}
    for file in args.capture.iterdir():
        if file.name=="marker.json":
            continue
        if file.suffix==".json":
            rows[file.stem] = read(file,64<<10)
        elif file.suffix==".xisf":
            images[file.stem] = read(file,8<<20)
        else:
            raise ValueError("Unexpected capture artifact")
    print(encode(assemble(matrix,classifier,ctx,marker,rows,images)).decode(),end="")


if __name__ == "__main__":
    main()
