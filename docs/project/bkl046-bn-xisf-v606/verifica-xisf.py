"""Independently compare BN pixel records to serialized XISF samples."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile

LIMIT = 8 << 20
PIXELS = (3, 8, 8)
FORMATS = {32: "f4", 64: "f8"}

def load_runtime(folder):
    sys.path.insert(0,str(folder))
    import numpy
    from xisf import XISF
    return numpy, XISF

def require(test, label):
    if not test:
        raise ValueError(label)

def pixel_bytes(raw, bits, runtime):
    """Decode a private snapshot so the bytes hashed and decoded are identical."""
    np, XISF = runtime
    require(bits in FORMATS and len(raw) >= 16 and len(raw) <= LIMIT, "XISF_INPUT_SIZE_OR_FORMAT")
    signature, header_size, _ = struct.unpack_from("<8sII", raw)
    require(signature == b"XISF0100" and 0 < header_size <= 256 << 10
            and 16 + header_size <= len(raw), "XISF_HEADER_MISMATCH")
    header = raw[16:16+header_size].upper()
    require(b"<!DOCTYPE" not in header and b"<!ENTITY" not in header, "XISF_UNEXPECTED_XML_DECLARATION")
    with tempfile.TemporaryDirectory(prefix="bn-xisf-") as name:
        image = Path(name)/"snapshot.xisf"
        image.write_bytes(raw)
        decoded = XISF(str(image),verify_checksums=True)
        records = decoded.get_images_metadata()
        require(len(records)==1, "XISF_IMAGE_COUNT")
        meta = records[0]
        require(tuple(meta["geometry"])==(8,8,3) and meta.get("colorSpace")=="RGB",
                "XISF_GEOMETRY_OR_COLOR")
        native = np.dtype(meta["dtype"])
        require(native.kind=="f" and native.itemsize*8==bits, "XISF_SAMPLE_FORMAT")
        if "compression" in meta:
            require(meta["compression"][1]==192*native.itemsize, "XISF_DECLARED_SAMPLE_SIZE")
        data = decoded.read_image(0,data_format="channels_first")
        require(data.shape==PIXELS and np.isfinite(data).all() and (data>=0).all() and (data<=1).all(),
                "XISF_SAMPLE_RANGE_OR_SHAPE")
        samples = data.astype("<"+FORMATS[bits],copy=False).tobytes(order="C")
        return samples, (meta["compression"][0] if "compression" in meta else None)

def verify_saved(raw, row, runtime):
    np, _ = runtime
    bits = row["targetBits"]
    require(bits in FORMATS and row["processReturned"] is True, "XISF_CASE_NOT_SUCCESSFUL")
    expected = np.asarray(row["reopenedTarget"],dtype="<"+FORMATS[bits])
    require(expected.shape==PIXELS[:1]+(64,) and np.isfinite(expected).all(), "XISF_EXPECTED_PIXEL_SHAPE")
    expected_bytes = expected.tobytes(order="C")
    actual, compression = pixel_bytes(raw,bits,runtime)
    require(actual==expected_bytes,"XISF_REOPENED_PIXELS_DIFFER")
    return {"fileSha256":sha256(raw).hexdigest(),"sampleSha256":sha256(actual).hexdigest(),
            "format":f"Float{bits}","samples":192,"compression":compression}

def selftest(path, root, spec):
    marker = json.loads(path.read_bytes())
    require(marker["kind"]=="fixture","FIXTURE_REQUIRED")
    runtime = load_runtime(root/"runtime")
    np, XISF = runtime
    fixtures = root/"fixtures"
    fixtures.mkdir()
    outcomes = []
    codecs = [None,"zlib","lz4","lz4hc","zstd"]
    for index,row in enumerate(marker["rows"]):
        codec = codecs[index%len(codecs)]
        file = fixtures/(row["id"]+".xisf")
        rgb = np.asarray(row["reopenedTarget"],dtype=FORMATS[row["targetBits"]]).reshape(PIXELS)
        XISF.write(str(file),rgb,creator_app="BKL046 v606 deterministic fixture",
                   codec=codec,shuffle=codec in ("lz4","lz4hc","zstd"),pixel_storage="Planar")
        saved = file.read_bytes()
        outcome = verify_saved(saved,row,runtime)
        one_bad = rgb.copy()
        one_bad[0,0,0] = np.nextafter(one_bad[0,0,0],np.asarray(1,dtype=rgb.dtype))
        changed = fixtures/"test-altered.xisf"
        XISF.write(str(changed),one_bad,creator_app="BKL046 one-ULP negative",pixel_storage="Planar")
        try:
            verify_saved(changed.read_bytes(),row,runtime)
        except ValueError as error:
            require(str(error)=="XISF_REOPENED_PIXELS_DIFFER","WRONG_NEGATIVE_RESULT")
        else:
            raise AssertionError("ONE_ULP_ALTERATION_ACCEPTED")
        finally:
            changed.unlink()
        outcomes.append({"case":row["id"],"requestedCodec":codec,**outcome})
    first = marker["rows"][0]
    coarse = fixtures/(first["id"]+".xisf")
    modified = bytearray(coarse.read_bytes())
    modified[-1] ^= 1
    try:
        verify_saved(bytes(modified),first,runtime)
    except Exception as error:
        require("checksum" in str(error).casefold() or str(error)=="XISF_REOPENED_PIXELS_DIFFER",
                "CORRUPTION_NOT_LOCALIZED")
        corruption = type(error).__name__
    else:
        raise AssertionError("ALTERED_CONTAINER_ACCEPTED")
    print(json.dumps({"schema":"BKL046-BN-XISF-pixels-v606", "cases":outcomes,"oneUlpRejected":len(outcomes),
                      "containerCorruptionRejected":corruption,"specSha256":sha256(spec.read_bytes()).hexdigest(),
                      "fixture":True,"pixInsightStarted":False,"scientificClosures":0},indent=2))

if __name__ == "__main__":
    selftest(*(Path(value) for value in sys.argv[1:]))
