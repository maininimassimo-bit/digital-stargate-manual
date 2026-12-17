from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import zipfile


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ORION = BASE / "BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
PHASE_REPORT = BASE / "BKL046-N11B-Drizzle-origine-fase-20261204" / "riscontro.json"
PHASE_PIN = "cae02b3970dc759298e9465e98bdd67772a3e39f7230bd70c98bcf23ebd8857f"
CODEC_PIN = "53a47f6b8807b0b2bcd0db5e2ae9a948fd18aeb62d770f84988f06c91f9dc316"
BASE_PIN = "262afd3ea4c13defd92e7a32eebc31960a2a466606a9077fa3282b39c6625d80"
BUILD = 1719
SIZE = 33
SHIFT = (2.3125, -1.1875)
DROP = .7
TOLERANCE = 2e-6
MAX_TRANSLATION = 3
SCALES = (1, 2)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, f"FIXTURE_INPUT_PIN:{path.name}")
    return raw


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def write(path, raw):
    with path.open("xb") as file:
        file.write(raw)
    need(path.read_bytes() == raw, "FIXTURE_WRITE_READBACK")


def scene(np):
    y, x = np.indices((SIZE, SIZE))
    reference = (32 + (7*x + 19*y + 31*x*y + 5*x*x) % 161) / 256
    shifted = (39 + (13*x + 3*y + 11*x*y + 17*y*y) % 173) / 256
    return reference.astype("float32"), shifted.astype("float32")


def probes(scale):
    # Fixed central rectangle in physical coordinates. No sample address comes from a fit.
    return list(range(16*scale-8, 16*scale+9)), list(range(16*scale-7, 16*scale+8))


def overlap(probes_axis, scale, phase, translation, offset, np):
    center = (np.asarray(probes_axis, dtype=float) - translation) / scale + phase
    delta = np.arange(SIZE) - offset
    width = .5 / scale
    half = DROP / 2
    return np.maximum(0, np.minimum(center[:, None] + width, delta + half)
                      - np.maximum(center[:, None] - width, delta - half)) / DROP


def render(images, scale, phase, translation, direction, np):
    px, py = probes(scale)
    intensity = np.zeros((len(py), len(px)))
    weight = np.zeros_like(intensity)
    for image, offsets in zip(images, ((0, 0), tuple(direction * k for k in SHIFT)), strict=True):
        wx = overlap(px, scale, phase[0], translation[0], offsets[0], np)
        wy = overlap(py, scale, phase[1], translation[1], offsets[1], np)
        intensity += wy @ image @ wx.T
        weight += wy.sum(axis=1)[:, None] * wx.sum(axis=1)[None, :]
    need(np.all(weight > 0), "TEMPLATE_INCOMPLETE_SUPPORT")
    return intensity / weight, weight


def scalar(images, x, y, scale, phase, translation, direction):
    # Direct overlap at one point independently checks separable rendering and axis order.
    center_x = (x - translation[0]) / scale + phase[0]
    center_y = (y - translation[1]) / scale + phase[1]

    def length(a, b):
        return max(0., min(a + .5/scale, b + DROP/2) - max(a - .5/scale, b - DROP/2)) / DROP

    value = weight = 0.
    for image, (dx, dy) in zip(images, ((0, 0), tuple(direction * k for k in SHIFT)), strict=True):
        for iy in range(SIZE):
            for ix in range(SIZE):
                w = length(center_x, ix-dx) * length(center_y, iy-dy)
                value += float(image[iy, ix]) * w
                weight += w
    return value / weight, weight


def library(images, np):
    templates = {}
    separations = {}
    translations = range(-MAX_TRANSLATION, MAX_TRANSLATION+1)
    for scale in SCALES:
        axis_phases = (0.,) if scale == 1 else (0., -.25)
        models = []
        for phase in product(axis_phases, repeat=2):
            for translation in product(translations, repeat=2):
                for direction in (1, -1):
                    sample, w = render(images, scale, phase, translation, direction, np)
                    models.append((phase, translation, direction, sample.ravel(), (w/w.max()).ravel()))
        # Minimum L-infinity distance of full intensities and normalized weights between template pairs.
        vectors = np.stack([np.concatenate((m[3], m[4])) for m in models])
        smallest = min(float(np.max(np.abs(vectors[i+1:]-anchor), axis=1).min())
                       for i, anchor in enumerate(vectors[:-1]))
        need(smallest > 100 * TOLERANCE, "AMBIGUOUS_TEMPLATE_LIBRARY")
        separations[str(scale)] = smallest
        templates[scale] = models
    return templates, separations


def vector(values, size, np, positive):
    need(type(values) is list and len(values) == size and all(type(v) in (float, int) for v in values),
         "ORIGIN_VECTOR_SHAPE")
    data = np.asarray(values, dtype=float)
    need(np.all(np.isfinite(data)) and (np.all(data > 0) if positive else np.all((0 <= data) & (data <= 1))),
         "ORIGIN_VECTOR_RANGE")
    return data


def assess(packet, fixture_pin, templates, np):
    need(type(packet) is dict and set(packet) == {"schema", "build", "fixtureSha256", "frames"}
         and packet["schema"] == "BKL046_DRIZZLE_PHASE_NUMERIC_V1" and type(packet["build"]) is int
         and packet["build"] == BUILD and packet["fixtureSha256"] == fixture_pin, "ORIGIN_SCOPE")
    frames = packet["frames"]
    need(type(frames) is list and len(frames) == len(SCALES), "ORIGIN_FRAME_COUNT")
    results = []
    for frame, scale in zip(frames, SCALES, strict=True):
        xs, ys = probes(scale)
        need(type(frame) is dict and set(frame) == {"scale", "shape", "x", "y", "values", "weights"}
             and type(frame["scale"]) is int and frame["scale"] == scale and frame["shape"] == [SIZE*scale]*2
             and frame["x"] == xs and frame["y"] == ys, "ORIGIN_FRAME_GEOMETRY")
        size = len(xs)*len(ys)
        sample = vector(frame["values"], size, np, False)
        w = vector(frame["weights"], size, np, True)
        w /= w.max()
        matches = [(p, t, d) for p, t, d, values, weights in templates[scale]
                   if max(float(np.max(np.abs(values-sample))), float(np.max(np.abs(weights-w)))) <= TOLERANCE]
        need(len(matches) == 1, "ORIGIN_NO_UNIQUE_MATCH")
        phase, translation, direction = matches[0]
        center = [16*scale + t-scale*p for t, p in zip(translation, phase, strict=True)]
        results.append(dict(scale=scale, phaseDetectorPixels=list(phase), translationOutputPixels=list(translation),
                            referenceCenterOutputIndex=center, matrixDirection=direction))
    need(results[0]["matrixDirection"] == results[1]["matrixDirection"], "ORIGIN_MATRIX_DIRECTION_CONFLICT")
    return dict(scales=results, provesNativeProvenance=False, authorizesAdmission=False)


def mock(images, pin, np, phases, translations, directions):
    frames = []
    for i, scale in enumerate(SCALES):
        xs, ys = probes(scale)
        value, weight = render(images, scale, phases[i], translations[i], directions[i], np)
        for rx, ry in ((2, 1), (12, 3), (0, 14), (8, 7)):
            expected = scalar(images, xs[rx], ys[ry], scale, phases[i], translations[i], directions[i])
            np.testing.assert_allclose((value[ry, rx], weight[ry, rx]), expected, rtol=0, atol=1e-14)
        frames.append(dict(scale=scale, shape=[SIZE*scale]*2, x=xs, y=ys, values=value.astype("float32").ravel().tolist(),
                           weights=(weight*(scale+1)).astype("float32").ravel().tolist()))
    return dict(schema="BKL046_DRIZZLE_PHASE_NUMERIC_V1", build=BUILD, fixtureSha256=pin, frames=frames)


def tests(images, pin, templates, np):
    translations = [(-2, 1), (3, -1)]
    examples = []
    for phase in product((0., -.25), repeat=2):
        for direction in (1, -1):
            packet = mock(images, pin, np, [(0., 0.), phase], translations, [direction]*2)
            result = assess(packet, pin, templates, np)
            for i, scale in enumerate(SCALES):
                row = result["scales"][i]
                need(row["matrixDirection"] == direction and row["translationOutputPixels"] == list(translations[i])
                     and row["phaseDetectorPixels"] == list((0., 0.) if scale == 1 else phase), "ORIGIN_WRONG_MODEL")
            examples.append(result)
    standard = mock(images, pin, np, [(0., 0.), (-.25, -.25)], translations, [1, 1])
    invalid = {
        "unsupportedPhase": mock(images, pin, np, [(0., 0.), (-.125, -.25)], translations, [1, 1]),
        "unsupportedTranslation": mock(images, pin, np, [(0., 0.), (-.25, -.25)], [(4, 0), (0, 0)], [1, 1]),
        "opposedDirections": mock(images, pin, np, [(0., 0.), (-.25, -.25)], translations, [1, -1]),
    }
    for key in ("wrongBuild", "wrongFixture", "shortVector", "swappedCoordinates", "flattened", "negativeWeight"):
        invalid[key] = deepcopy(standard)
    invalid["wrongBuild"]["build"] = 1706
    invalid["wrongFixture"]["fixtureSha256"] = "0"*64
    invalid["shortVector"]["frames"][1]["values"].pop()
    swapped = invalid["swappedCoordinates"]["frames"][1]
    swapped["x"], swapped["y"] = swapped["y"], swapped["x"]
    flat = invalid["flattened"]["frames"][1]
    flat["values"] = [.5] * len(flat["values"])
    invalid["negativeWeight"]["frames"][0]["weights"][0] = -1
    rejected = {}
    for key, packet in invalid.items():
        try:
            assess(packet, pin, templates, np)
        except ValueError as error:
            rejected[key] = str(error)
        else:
            raise ValueError(f"INVALID_FIXTURE_ACCEPTED:{key}")
    return examples, rejected


def main():
    read(PHASE_REPORT, PHASE_PIN)
    read(ORION / "verifica.py", CODEC_PIN)
    codec = runpy.run_path(str(ORION / "verifica.py"))
    mode, arg1, arg2 = sys.argv[1:]
    runtime = Path(arg1) if mode == "assemble" else Path(arg2)
    sys.path.insert(0, str(runtime))
    import numpy as np

    images = scene(np)
    with zipfile.ZipFile(ORION / "xdrz-maschera.zip") as source:
        read(ORION / "xdrz-maschera.zip", BASE_PIN)
        header = source.read("witness/reference.xisf")
        codec["decode_xisf"](header, np)

    matrix = np.eye(3)
    matrix[:2, 2] = SHIFT
    files = {"reference.xisf": codec["pack_xisf"](images[0], header, np),
             "shifted.xisf": codec["pack_xisf"](images[1], header, np),
             "reference.xdrz": codec["xml"]("reference.xisf", np.eye(3), None),
             "shifted.xdrz": codec["xml"]("shifted.xisf", matrix, None)}
    protocol = dict(schema="BKL046_DRIZZLE_PHASE_FIXTURE_V1", build=BUILD,
                    syntheticInput=True, dropShrink=DROP, alignmentOrigin=[0, 0],
                    translateReferenceToSource=list(SHIFT), scales=list(SCALES),
                    probes={str(s): dict(x=probes(s)[0], y=probes(s)[1]) for s in SCALES},
                    maxTranslationOutputPixels=MAX_TRANSLATION, tolerance=TOLERANCE,
                    assets={name: digest(raw) for name, raw in files.items()})
    files["protocollo.json"] = encode(protocol)
    templates, separation = library(images, np)
    if mode == "assess":
        packet = json.loads(Path(arg1).read_bytes())
        print(encode(assess(packet, digest(files["protocollo.json"]), templates, np)).decode(), end="")
        return
    need(mode == "assemble", "UNKNOWN_MODE")
    out = Path(arg2)
    fixture = out / "testimone.zip"
    pin = digest(files["protocollo.json"])
    positives, negatives = tests(images, pin, templates, np)
    with zipfile.ZipFile(fixture, "x", compression=zipfile.ZIP_STORED) as target:
        for name, raw in sorted(files.items()):
            target.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 4, 0, 0, 0)), raw)
    with zipfile.ZipFile(fixture) as reloaded:
        need(set(reloaded.namelist()) == set(files)
             and all(reloaded.read(name) == raw for name, raw in files.items()), "FIXTURE_ARCHIVE_READBACK")
    report = dict(phaseReportSha256=PHASE_PIN, protocolSha256=pin, archiveSha256=digest(fixture.read_bytes()),
                  templates={str(scale): len(rows) for scale, rows in templates.items()},
                  minimumTemplateSeparation=separation, acceptedSyntheticModels=positives, refused=negatives,
                  samplesPerFrame=17*15, nativeExecutions=0, scientificClosures=0, admissionRequested=False)
    write(out / "riscontro.json", encode(report))
    print(encode({k: report[k] for k in ("templates", "minimumTemplateSeparation", "archiveSha256")}).decode(), end="")


if __name__ == "__main__":
    main()