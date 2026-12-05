"""Verify the optical solver from six full-size synthetic XISF originals."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
from xml.etree import ElementTree as ET

base, source, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
spec = importlib.util.spec_from_file_location("probe", source)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

def label(name):
    return sha256(("fixture " + name).encode()).hexdigest()

a, b = 250, 1030
ticks = [100, 215, 415, 575, 800, 990, 1170, 1300]
pulse_width = 85
shape = (2160, 2752)
dt = {"pulse": b-a, "pulseDark": b-a, "short":100, "shortDark":100, "long":200, "longDark":200}
rects = [[100+i*24, 100, 8, 8] for i in range(len(ticks))]
policy = {"schema": "BKL051_F06_OPTICAL_PULSE_POLICY_V1", "integrationModel": "single_contiguous_gate",
          "counterId":"fixture-diode-counter", "frequencyHz":1000000, "patchCalibrationSha256":label("patches"),
          "maxEdgeWidthTick":30, "filterName":"Green", "pixelLimits": {"linearityCapAdu":50000,
          "differenceBudgetAduPerPixel":2, "rateGuardPpm":10000}}
scope = {"schema":"BKL051_F06_OPTICAL_PHOTODIODE_WITNESS_FIXTURE_V1",
         "counterId":policy["counterId"],"frequencyHz":policy["frequencyHz"],
         "photodiodeLogSha256":label("photodiode"),"coarseStartBracketTick":[150,500],
         "coarseEndBracketTick":[900,1400],"pulses":[{"id":f"pulse-{i}", "patchId":f"patch-{i}", "region":rects[i],
         "startTick":[t-1,t+1],"endTick":[t+pulse_width-1,t+pulse_width+1]} for i,t in enumerate(ticks)]}

def write(root, role, *, saturation=False, nonlinearity=False, duration=None, filter_name="Green", below_dark=False):
    kind = probe.KINDS[role]
    exp_us = dt[role] if duration is None else duration
    doc = ET.Element("xisf", xmlns="http://www.pixinsight.com/xisf")
    image = ET.SubElement(doc, "Image", geometry="2752:2160:1", sampleFormat="UInt16",
                          imageType=kind, location="attachment:4096:11888640")
    keywords = probe.SETTINGS | {"IMAGETYP":kind, "FILTER":filter_name, "EXPTIME":f"0.{exp_us:06d}"}
    for key, value in keywords.items():
        ET.SubElement(image, "FITSKeyword", name=key, value=value)
    body = ET.tostring(doc)
    header = b"XISF0100"+struct.pack("<II",len(body),0)+body
    pixels = np.full(shape, 1000, dtype="<u2")
    pixels[0,0] = 1001 + list(probe.KINDS).index(role)
    if kind == "FLAT":
        for i, t in enumerate(ticks):
            x,y,w,h = rects[i]
            overlap = max(0, min(b,t+pulse_width)-max(a,t)) if role == "pulse" else dt[role]
            pixels[y:y+h, x:x+w] = 1000 + (19+i)*overlap
        if saturation:
            pixels[100,100] = 65535
        if below_dark:
            pixels[100:108,100:108] = 900
        if nonlinearity:
            pixels[100:108,100:108] += 500
    path = root / (role+".xisf")
    with path.open("wb") as stream:
        stream.write(header)
        stream.seek(4096)
        stream.write(memoryview(pixels).cast("B"))
    return {"relative":path.name,"headerSha256":sha256(header).hexdigest(),
            "fileSha256":sha256(path.read_bytes()).hexdigest()}

with tempfile.TemporaryDirectory(prefix="DSG-F06-optical-xisf-") as work:
    root = Path(work).resolve(strict=True)
    records = {role:write(root,role) for role in probe.KINDS}
    manifest = {"schema":"BKL051_F06_OPTICAL_XISF_INGRESS_V1","frames":records,
                "referenceOpticalTicks":{"short":100,"long":200},
                "witnessSha256":probe.sha(probe.packet(scope)),"policySha256":probe.sha(probe.packet(policy)),
                "photodiodeLogSha256":scope["photodiodeLogSha256"],"patchCalibrationSha256":policy["patchCalibrationSha256"],
                **policy["pixelLimits"]}
    def verify(plan=manifest, witness=scope):
        return probe.validate(base, root, probe.packet(policy), probe.packet(witness), probe.packet(plan), np)
    result = verify()
    measure = result["edge"]["edgeBracketsTick"]
    assert measure["start"][0] <= a <= measure["start"][1]
    assert measure["end"][0] <= b <= measure["end"][1]
    assert result["fullReadXisfFrames"] == 6

    negatives = []
    def refuse(label, expected, plan=manifest, witness=scope):
        try:
            verify(plan, witness)
        except ValueError as exc:
            if str(exc) != expected:
                raise AssertionError(f"{label}: expected {expected}, got {exc}") from exc
        else:
            raise AssertionError(f"Unexpected acceptance for {label}")
        negatives.append({"case":label,"error":expected})
    reject = deepcopy(manifest)
    reject["frames"]["pulse"]["fileSha256"] = "0"*64
    refuse("changed full original digest", "F06_INPUT_PIN", reject)
    reject = deepcopy(manifest)
    reject["frames"]["pulse"]["headerSha256"] = "0"*64
    refuse("changed exposure header digest", "F06_PATCH_HEADER_BINDING", reject)
    reject = deepcopy(manifest)
    reject["linearityCapAdu"] = 65535
    refuse("witness cannot raise the saturation threshold", "F06_PATCH_LIMIT_POLICY", reject)
    scope_wrong = deepcopy(scope)
    scope_wrong["pulses"][1]["region"] = scope_wrong["pulses"][0]["region"]
    reject = deepcopy(manifest)
    reject["witnessSha256"] = probe.sha(probe.packet(scope_wrong))
    refuse("overlapping independently illuminated regions", "F06_PATCH_REGION_OVERLAP", reject, scope_wrong)
    reject = deepcopy(manifest)
    reject["frames"]["pulse"] = write(root, "pulse", saturation=True)
    refuse("saturated patch", "F06_PATCH_RAIL", reject)
    reject = deepcopy(manifest)
    reject["frames"]["pulse"] = write(root, "pulse", below_dark=True)
    refuse("background difference beyond approved budget", "F06_PATCH_NEGATIVE_SIGNAL", reject)
    reject = deepcopy(manifest)
    reject["frames"]["pulse"] = write(root, "pulse", filter_name="Blue")
    refuse("other optical filter", "F06_PATCH_CAMERA_SETTINGS", reject)
    write(root, "pulse")
    reject = deepcopy(manifest)
    reject["frames"]["long"] = write(root, "long", nonlinearity=True)
    refuse("short and long reference rates disagree", "F06_PATCH_NONLINEAR_REFERENCE", reject)
    write(root, "long")
    reject = deepcopy(manifest)
    reject["frames"]["shortDark"] = write(root, "shortDark", duration=140)
    refuse("dark exposure mismatch", "F06_PATCH_DARK_DURATION", reject)

report = {"schema":"BKL051_F06_OPTICAL_ORIGINALS_EDGE_LAB_TEST_V1", "result":result,
          "trueGateTicks":[a,b], "refusals":negatives, "fullSizeSyntheticImages":True,
          "nativeAdmissionRequested":False, "scientificClosures":0, "physicalCameraAcquired":False}
with output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
