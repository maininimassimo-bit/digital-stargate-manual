from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import zipfile


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
GEOMETRY = BASE / "BKL046-N11B-Drizzle-testimone-frazionario-20261204"
ORION = BASE / "BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
GEOMETRY_SOURCE = "1ae130e4dd3df83c28f2fd81d7eda3db808594fe0fcea4cb3fa1ad0144539e47"
GEOMETRY_PROTOCOL = "4ddbb21d31b460324cdc232e48b26f42a5d8acbd8496924161f2dd9caf1b6f17"
GEOMETRY_ARCHIVE = "9424d1fb336cd9cb139ccf11afdf990e645484d699d8e64b1afd982e939f19c5"
DQ_ARCHIVE = "262afd3ea4c13defd92e7a32eebc31960a2a466606a9077fa3282b39c6625d80"
CODEC = "53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316"
BUILD = 1719
KINDS = ("unmasked", "reservedBit", "activeBit")
TOL = 2e-6


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, "WITNESS_PIN_MISMATCH")
    return raw


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "WITNESS_DUPLICATE_FIELD")
        result[key] = value
    return result


def nonfinite(value):
    raise ValueError(f"WITNESS_NONFINITE:{value}")


def decode(raw):
    need(0 < len(raw) <= 1_000_000, "WITNESS_BYTES")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def load(np):
    read(GEOMETRY / "testimone.py", GEOMETRY_SOURCE)
    geo = runpy.run_path(str(GEOMETRY / "testimone.py"))
    with zipfile.ZipFile(BytesIO(read(GEOMETRY / "testimone.zip", GEOMETRY_ARCHIVE))) as fixture:
        protocol = fixture.read("protocollo.json")
        need(digest(protocol) == GEOMETRY_PROTOCOL, "GEOMETRY_PROTOCOL")
        assets = decode(protocol)["assets"]
        need(set(fixture.namelist()) == set(assets) | {"protocollo.json"} and len(fixture.namelist()) == 5,
             "GEOMETRY_MEMBERS")
        for name, binding in assets.items():
            need(digest(fixture.read(name)) == binding, "GEOMETRY_ASSET")
    images = geo["scene"](np)
    templates, _ = geo["library"](images, np)

    read(ORION / "verifica.py", CODEC)
    codec = runpy.run_path(str(ORION / "verifica.py"))
    with zipfile.ZipFile(BytesIO(read(ORION / "xdrz-maschera.zip", DQ_ARCHIVE))) as fixture:
        manifest = decode(fixture.read("manifest.json"))

        def verified(name):
            name = "witness/" + name
            raw = fixture.read(name)
            need(len(raw) == manifest[name]["bytes"] and digest(raw) == manifest[name]["sha256"], "DQ_MEMBER")
            return raw

        reference = codec["decode_xisf"](verified("reference.xisf"), np)
        shifted = codec["decode_xisf"](verified("shifted.xisf"), np)
        for label, file, source in (
            ("reference", "reference.xdrz", "reference.xisf"),
            *((kind, f"shifted-{kind}.xdrz", "shifted.xisf") for kind in KINDS),
        ):
            raw = verified(file)
            doc = codec["ET"].fromstring(raw)
            need(doc.find(codec["tag"]("SourceImage")).text == source, "DQ_SOURCE")
            matrix = np.eye(3)
            if label != "reference":
                matrix[:2, 2] = [2, -1]
            encoded = doc.find(codec["tag"]("AlignmentMatrix")).text
            np.testing.assert_array_equal(np.array(encoded.split(","), dtype=float).reshape(3, 3), matrix)
            mask = codec["decode_mask"](raw, np)
            expected = np.zeros((33, 33), dtype="uint8")
            if label == "activeBit":
                expected[12, 15] = 4
            if label == "reservedBit":
                expected[12, 15] = 64
            np.testing.assert_array_equal(mask, expected)
    return geo, images, templates, (reference, shifted)


def dq_probes(scale):
    # At scale 2 include both rejection addresses under every supported integer translation.
    if scale == 1:
        return list(range(8, 25)), list(range(8, 25))
    return list(range(20, 45)), list(range(19, 46))


def models(frame, geometry, dq_images, geo, np):
    scale = frame["scale"]
    x, y = dq_probes(scale)
    px, py = geometry["phaseDetectorPixels"]
    tx, ty = geometry["translationOutputPixels"]

    expected = {}
    for mode, masked in (("detector", (15, 12)), ("reference", (17, 11)), ("ignored", None)):
        values = np.zeros((len(y), len(x)))
        weights = np.zeros_like(values)
        for i, image in enumerate(dq_images):
            ox, oy = (2, -1) if i else (0, 0)
            wx = geo["overlap"](x, scale, px, tx, ox, np)
            wy = geo["overlap"](y, scale, py, ty, oy, np)
            values += wy @ image @ wx.T
            weights += wy.sum(axis=1)[:, None] * wx.sum(axis=1)[None, :]
            if i and masked is not None:
                mx, my = masked
                contribution = wy[:, my, None] * wx[None, :, mx]
                values -= image[my, mx] * contribution
                weights -= contribution
        need(np.all(weights > 0), "DQ_MODEL_SUPPORT")
        expected[mode] = (values/weights, weights)
    # Addressing models have to separate at the measured geometry, including the two controls.
    fingerprints = [np.concatenate((v.ravel(), (w/w.max()).ravel())) for v, w in expected.values()]
    separation = min(float(np.max(np.abs(a-b))) for i, a in enumerate(fingerprints) for b in fingerprints[i+1:])
    need(separation > 100*TOL, "DQ_AMBIGUOUS_MODELS")
    return expected, separation


def compare(frame, expected, size, geo, np):
    values = geo["vector"](frame["values"], size, np, False)
    weight = geo["vector"](frame["weights"], size, np, True)
    v, w = expected
    return max(float(np.max(np.abs(v.ravel()-values))),
               float(np.max(np.abs((w/w.max()).ravel()-weight/weight.max())))) <= TOL


def assess(raw_geometry, raw_dq, pins, context, np):
    need((digest(raw_geometry), digest(raw_dq)) == pins, "CAPTURE_PACKET_PIN_MISMATCH")
    geo, _, templates, dq_images = context
    geometry = geo["assess"](decode(raw_geometry), GEOMETRY_PROTOCOL, templates, np)
    need(all(row["matrixDirection"] == 1 for row in geometry["scales"]), "DQ_MATRIX_NOT_QUALIFIED")
    packet = decode(raw_dq)
    need(type(packet) is dict and set(packet) == {"schema", "build", "fixtureSha256", "geometryCaptureSha256", "frames"}
         and packet["schema"] == "BKL046_DQ_CONDITIONAL_NUMERIC_V1" and type(packet["build"]) is int
         and packet["build"] == BUILD and packet["fixtureSha256"] == DQ_ARCHIVE
         and packet["geometryCaptureSha256"] == pins[0], "DQ_CAPTURE_SCOPE")
    frames = packet["frames"]
    order = [(s, k) for s in (1, 2) for k in KINDS]
    need(type(frames) is list and len(frames) == len(order), "DQ_CAPTURE_COUNT")
    for frame, (scale, kind) in zip(frames, order, strict=True):
        x, y = dq_probes(scale)
        need(type(frame) is dict and set(frame) == {"scale", "case", "shape", "x", "y", "values", "weights"}
             and type(frame["scale"]) is int and frame["scale"] == scale and frame["case"] == kind
             and frame["shape"] == [33*scale]*2 and frame["x"] == x and frame["y"] == y, "DQ_CAPTURE_GEOMETRY")

    choices = []
    margins = []
    for scale, row in enumerate(geometry["scales"], 1):
        controls = frames[(scale-1)*3:scale*3]
        expected, separation = models(controls[0], row, dq_images, geo, np)
        size = len(controls[0]["x"])*len(controls[0]["y"])
        need(compare(controls[0], expected["ignored"], size, geo, np), "DQ_UNMASKED_BASELINE")
        need(compare(controls[1], expected["ignored"], size, geo, np), "DQ_RESERVED_BIT_BASELINE")
        matches = [key for key, prediction in expected.items() if compare(controls[2], prediction, size, geo, np)]
        need(len(matches) == 1 and matches[0] != "ignored", "DQ_NO_DISTINCT_ACTIVE_BIT_EFFECT")
        choices.append(matches[0])
        margins.append(separation)
    need(choices[0] == choices[1], "DQ_ADDRESSING_CONFLICT")
    return dict(schema="BKL046_N11B_GEOMETRY_DQ_NUMERIC_V1", geometry=geometry["scales"],
                geometryCaptureSha256=pins[0], dqCaptureSha256=pins[1], addressing=choices[0],
                minimumModelSeparation=min(margins), supportsDetectorCoordinateModel=choices[0]=="detector",
                establishesNativeProvenance=False, authorizesAdmission=False)


def mock(context, np, phases, offsets, directions, variants, reserved="ignored"):
    geo, images, templates, dq_images = context
    phase_raw = encode(geo["mock"](images, GEOMETRY_PROTOCOL, np, phases, offsets, directions))
    frames = []
    for idx, scale in enumerate((1, 2)):
        x, y = dq_probes(scale)
        row = dict(phaseDetectorPixels=phases[idx], translationOutputPixels=offsets[idx])
        book, _ = models({"scale":scale}, row, dq_images, geo, np)
        for kind, mode in zip(KINDS, ("ignored", reserved, variants[idx]), strict=True):
            v, w = book[mode]
            frames.append(dict(scale=scale, case=kind, shape=[33*scale]*2, x=x, y=y,
                               values=v.astype("float32").ravel().tolist(),
                               weights=(w*(scale+1)).astype("float32").ravel().tolist()))
    return phase_raw, dict(schema="BKL046_DQ_CONDITIONAL_NUMERIC_V1", build=BUILD, fixtureSha256=DQ_ARCHIVE,
                           geometryCaptureSha256=digest(phase_raw), frames=frames)


def test(context, np):
    args = (context,np,[(0.,0.),(-.25,-.25)],[(-2,1),(3,-1)],[1,1])

    def evaluate(geometry, packet):
        dq = encode(packet)
        return assess(geometry, dq, (digest(geometry),digest(dq)), context, np)

    accepted = []
    for fractional in ((0.,0.),(-.25,0.),(0.,-.25),(-.25,-.25)):
        for mode in ("detector","reference"):
            current = (context,np,[(0.,0.),fractional],args[3],args[4])
            raw, candidate = mock(*current, [mode]*2)
            result = evaluate(raw,candidate)
            need(result["addressing"] == mode and result["supportsDetectorCoordinateModel"] == (mode=="detector"),
                 "DQ_WRONG_ADDRESSING")
            accepted.append(result)
    raw, detector = mock(*args, ["detector"]*2)
    _, ignored = mock(*args, ["ignored"]*2)
    _, inconsistent = mock(*args, ["detector","reference"])
    _, reserved = mock(*args, ["detector"]*2, reserved="detector")
    other_geo, other_dq = mock(*args[:4], [-1,-1], ["detector"]*2)
    incorrect = deepcopy(detector)
    incorrect["frames"][0]["values"][1] = 0.
    shifted_geo = encode(context[0]["mock"](context[1], GEOMETRY_PROTOCOL, np,
                         [(0.,0.),(0.,0.)], args[3], args[4]))
    stale_fit = deepcopy(detector)
    stale_fit["geometryCaptureSha256"] = digest(shifted_geo)
    refusal = {}
    for name, g, packet, expected in (
        ("ignoredActiveMask",raw,ignored,"DQ_NO_DISTINCT_ACTIVE_BIT_EFFECT"),
        ("inconsistentScales",raw,inconsistent,"DQ_ADDRESSING_CONFLICT"),
        ("reservedBitUsed",raw,reserved,"DQ_RESERVED_BIT_BASELINE"),
        ("reverseMatrix",other_geo,other_dq,"DQ_MATRIX_NOT_QUALIFIED"),
        ("alteredUnmaskedSample",raw,incorrect,"DQ_UNMASKED_BASELINE"),
        ("substitutedGeometry",shifted_geo,detector,"DQ_CAPTURE_SCOPE"),
        ("reboundButWrongGeometry",shifted_geo,stale_fit,"DQ_UNMASKED_BASELINE"),
    ):
        try:
            evaluate(g,packet)
        except ValueError as error:
            need(str(error) == expected, str(error))
            refusal[name] = expected
        else:
            raise ValueError(f"DQ_ACCEPTED_NEGATIVE:{name}")
    try:
        assess(raw, encode(detector), ("0"*64,digest(encode(detector))), context, np)
    except ValueError as error:
        need(str(error) == "CAPTURE_PACKET_PIN_MISMATCH", str(error))
        refusal["wrongExternalPin"] = str(error)
    else:
        raise ValueError("DQ_ACCEPTED_PIN")
    return accepted, refusal


def main():
    mode, runtime, *arguments = sys.argv[1:]
    sys.path.insert(0, runtime)
    import numpy as np

    context = load(np)
    if mode == "assess":
        geo, dq, pin1, pin2 = arguments
        print(encode(assess(Path(geo).read_bytes(), Path(dq).read_bytes(), (pin1,pin2), context, np)).decode(), end="")
        return
    need(mode == "self-test" and len(arguments) == 1, "DQ_MODE")
    examples, refused = test(context, np)
    separations = []
    for scale in (1, 2):
        phases = (0.,) if scale == 1 else (0., -.25)
        for px in phases:
            for py in phases:
                for tx in range(-3, 4):
                    for ty in range(-3, 4):
                        row = dict(phaseDetectorPixels=(px, py), translationOutputPixels=(tx, ty))
                        _, margin = models({"scale":scale}, row, context[3], context[0], np)
                        separations.append(margin)
    report = dict(geometryArchiveSha256=GEOMETRY_ARCHIVE, geometryProtocolSha256=GEOMETRY_PROTOCOL,
                  dqArchiveSha256=DQ_ARCHIVE, acceptedExamples=examples, refused=refused,
                  geometriesWithDistinctDqModels=len(separations), minimumSeparation=min(separations),
                  mode="offline", admissionRequested=False, nativeExecutions=0, scientificClosures=0)
    data = encode(report)
    with Path(arguments[0]).open("xb") as file:
        file.write(data)
    need(Path(arguments[0]).read_bytes() == data, "DQ_REPORT_REREAD")
    print(json.dumps({"accepted":len(examples),"refused":len(refused)}))


if __name__ == "__main__":
    main()