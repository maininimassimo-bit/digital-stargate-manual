"""Replay archived LocalNormalization and ImageIntegration outputs without PixInsight."""
from base64 import b64decode
from hashlib import sha256
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

SIZE = 256 * 256
PIXELS = struct.Struct(f"<{SIZE}d")
SCENES = ("identity", "additive", "multiplicative", "combined")
GEOMETRY = {"width": 256, "height": 256, "channels": 1, "bits": 64}


def digest(raw):
    return sha256(raw).hexdigest()


def read_archive(root, folder, series, pin, count):
    stem = f"LocalNormalization-{series}-v1"
    path = root / folder / f"Prove-{stem}.zip"
    raw = path.read_bytes()
    assert digest(raw) == pin
    manifest_name = f"Archivio-{stem}.json"
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read(manifest_name))["artifacts"]
        names = {member["archivePath"] for member in manifest}
        assert len(names) == len(manifest) == count
        assert set(archive.namelist()) == names | {manifest_name}
        assert len(archive.namelist()) == len(names) + 1
        data = {n: archive.read(n) for n in names}
    for member in manifest:
        assert digest(data[member["archivePath"]]) == member["sha256"]
    return data


def leaf(data, suffix):
    raw, = (value for name, value in data.items() if name.split("/",1)[1].split("-",1)[1] == suffix)
    return raw


def pixels(raw):
    magic, length, reserved = struct.unpack_from("<8sII", raw)
    assert magic == b"XISF0100" and reserved == 0 and 16 + length <= len(raw)
    root = ET.fromstring(raw[16:16+length])
    image, = root.findall("{*}Image")
    storage, offset, count = image.attrib["location"].split(":")
    offset, count = int(offset), int(count)
    assert storage == "attachment" and "compression" not in image.attrib
    assert image.attrib["sampleFormat"] == "Float64" and image.attrib["geometry"] == "256:256:1"
    assert image.get("byteOrder","little") == "little"
    assert count == PIXELS.size and 16 + length <= offset <= len(raw) - count
    output = PIXELS.unpack_from(raw, offset)
    assert all(map(isfinite, output))
    return raw[offset:offset+count], output


def difference(a, b):
    residuals = [x-y for x,y in zip(a,b,strict=True)]
    return {"maxAbs":max(map(abs,residuals)), "rmse":sqrt(fsum(x*x for x in residuals)/len(residuals))}


def mean(rows):
    return [fsum(values)/len(rows) for values in zip(*rows,strict=True)]


def lz4_block(raw, size):
    """Expand a raw LZ4 block with bounded output."""
    out = bytearray()
    position = 0

    def length(n):
        nonlocal position
        if n == 15:
            extension = 255
            while extension == 255:
                assert position < len(raw)
                extension = raw[position]
                position += 1
                n += extension
        return n

    while position < len(raw):
        token = raw[position]
        position += 1
        literals = length(token >> 4)
        assert position+literals <= len(raw) and len(out)+literals <= size
        out.extend(raw[position:position+literals])
        position += literals
        if position == len(raw):
            break
        assert position+2 <= len(raw)
        offset, = struct.unpack_from("<H",raw,position)
        position += 2
        count = length(token & 15) + 4
        assert 0<offset<=len(out) and len(out)+count<=size
        for _ in range(count):
            out.append(out[-offset])
    assert len(out) == size
    return out


def read_xnml(raw, scene):
    root = ET.fromstring(raw)
    assert root.tag.endswith("}xnml") and root.attrib["version"] == "1.0"
    assert root.find("{*}ReferenceImage").text.endswith("/identity.xisf")
    assert root.find("{*}TargetImage").text.endswith("/"+scene+".xisf")
    assert root.find("{*}ReferenceGeometry").attrib == {
        "width":"256","height":"256","numberOfChannels":"1"}
    model = root.find("{*}LocalNormalization")
    assert model.attrib == {"scale":"64","version":"1"}
    coeffs={}
    for role in ("Scale","ZeroOffset"):
        cell = model.find("{*}"+role)
        assert cell.attrib == {"width":"32","height":"32","numberOfChannels":"1","sampleFormat":"Float32"}
        channel, = cell.findall("{*}ChannelData")
        assert channel.attrib["compression"] == "LZ4+sh"
        sub, = channel.findall("{*}Subblock")
        assert sub.attrib["uncompressedSize"] == "4096"
        raw = lz4_block(b64decode(sub.text,validate=True),4096)
        unshuffled=bytes(raw[j*1024+i] for i in range(1024) for j in range(4))
        vals=struct.unpack("<1024f",unshuffled)
        assert all(map(isfinite, vals)) and len(set(vals)) == 1
        coeffs[role] = {"value":vals[0],"gridCells":len(vals),"sampleSha256":digest(unshuffled)}
    return coeffs


def consumer(root):
    pin = "817a1fa1f9a04d4e58ddc9ee7783ffd6f3280d312e5e498b9a95ec4fbeb28843"
    data = read_archive(root,"local-normalization-consumer-analysis-v1","consumatore",pin,61)
    old=json.loads(data["evidence/020-receipt.json"])
    report=json.loads(data["evidence/046-receipt.json"])
    assert old["status"]=="RUNNING" and old["cases"]==[] and old["build"]==report["build"]==1706
    assert report["status"]=="COMPLETED_NATIVE_LOCAL_NORMALIZATION_CONSUMER_RECOVERY"
    images={}
    outputs={}
    raw_inputs, normalized, reconstructed = {},{},{}
    for scene in SCENES:
        baseline, _=pixels(leaf(data,scene+"-baseline.xisf"))
        native, raw_inputs[scene]=pixels(leaf(data,scene+".xisf"))
        assert native == baseline
        _, normalized[scene]=pixels(leaf(data,scene+"_LN.xisf"))
        params=read_xnml(leaf(data,scene+".xnml"),scene)
        s,b=(params[k]["value"] for k in ("Scale","ZeroOffset"))
        values=[s*x+b for x in raw_inputs[scene]]
        reconstructed[scene]=values
        err=difference(values,normalized[scene])
        assert err["maxAbs"]<2e-7
        images[scene]={"model":params,"reconstructedToSaved":err,"rawUnchangedFromBaseline":True}
    recovered=report["recoveredRawOutput"]
    assert recovered["geometry"] == GEOMETRY
    raw_bits, outputs["raw_no_norm"] = pixels(leaf(data,"raw_no_norm-integration.xisf"))
    assert raw_bits == PIXELS.pack(*recovered["pixels"])
    for case in report["cases"]:
        ident=case["caseID"]
        assert case["status"]=="OBSERVED" and case["executeReturned"] is True and case["saved"]
        assert case["geometry"]==GEOMETRY and case["reopenDifference"]==0 and ident not in outputs
        assert case["numberOfImages"]==len(case["imageData"])==(3 if ident=="raw_missing_combined_xnml" else 4)
        assert all(row[0]==1 for row in case["imageData"])
        actual,outputs[ident]=pixels(leaf(data,ident+"-integration.xisf"))
        assert actual==PIXELS.pack(*case["outputPixels"])
    represented={
       "raw_no_norm":list(raw_inputs.values()),
       "raw_with_xnml":list(normalized.values()),
       "normalized_no_norm":list(normalized.values()),
       "raw_missing_combined_xnml":[normalized[scene] for scene in SCENES if scene!="combined"],
    }
    assert set(outputs)==set(represented)
    observed={name:difference(output,mean(represented[name])) for name,output in outputs.items()}
    assert all(item["maxAbs"]<2e-8 for item in observed.values())
    no_xnml=difference(outputs["raw_with_xnml"],outputs["raw_no_norm"])
    pre_norm=difference(outputs["raw_with_xnml"],outputs["normalized_no_norm"])
    assert no_xnml["rmse"]>0.0039 and pre_norm["maxAbs"]<2e-8
    return {"archiveSha256":pin,"membersVerified":len(data),"build":1706,"xisfRead":16,
            "integrationOutputsBitExact":4,"models":images,"outputToExpectedMean":observed,
            "xnmlIntegrationVsUnnormalized":no_xnml,"xnmlIntegrationVsPrenormalized":pre_norm,
            "xnmlOutputToReconstructedFourInputMean":difference(outputs["raw_with_xnml"],mean(list(reconstructed.values()))),
            "missingCombinedOutputToReconstructedThreeInputMean":difference(outputs["raw_missing_combined_xnml"],
                mean([reconstructed[scene] for scene in SCENES if scene!="combined"])),
            "recoveredRawApiImageCountAvailable":False,"consumerInputsWithMissingCombinedXnml":3}


def affine(root):
    pin="365b1ed44c74901be3fd18796e7bebae339141cec6939c7d5240739c39d9028c"
    data=read_archive(root,"local-normalization-affine-analysis-v1","affine",pin,76)
    report=json.loads(data["evidence/066-receipt.json"])
    assert report["build"]==1706 and len(report["cases"])==16
    bits,reference=pixels(leaf(data,"reference.xisf"))
    assert bits==PIXELS.pack(*report["referencePixels"])
    results=[]
    for case in report["cases"]:
        name=case["caseID"]
        assert case["status"]=="OBSERVED" and case["geometry"]==GEOMETRY and case["saved"]
        assert case["referenceDifference"]==case["reopenDifference"]==0
        packed,actual=pixels(leaf(data,name+"-output.xisf"))
        assert packed==PIXELS.pack(*case["afterPixels"])
        if not case["executeReturned"]:
            assert packed==PIXELS.pack(*case["beforePixels"])
        results.append({"case":name,"returned":case["executeReturned"],"toReference":difference(actual,reference)})
    assert len({c["case"] for c in results})==16
    assert sum(not c["returned"] for c in results)==2
    return {"archiveSha256":pin,"membersVerified":len(data),"build":1706,"xisfRead":17,
            "outputsBitExact":16,"failedReturnsPreservingInputBitExact":2,"cases":results}


if __name__ == "__main__":
    root,out=map(Path,sys.argv[1:])
    report={"schema":"BKL046-LN-XNML-archive-replay-v648","consumer":consumer(root),"affine":affine(root),
        "nativeTrialsStarted":0,"operationalValidation":False}
    with out.open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(report,indent=2)+"\n")
