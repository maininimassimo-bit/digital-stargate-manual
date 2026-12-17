"""Bind the DECam pre-MGC callback to the frozen FITS inputs and XISF reader."""
from hashlib import sha256
import json
from pathlib import Path


PLAN_SHA256 = "51a346d4322520a77f3a1b817d71077914f68610396d025af1c7590fc68a6b34"
DECODER_SHA256 = "fb26ff677fa92babc1e9450b13e54420fd03fab385d53c2a49da52c20cbb5126"
OPERATION = "BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"


def digest(data):
    return sha256(data).hexdigest()


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"DECAM_SPFC_FROZEN_INPUT:{path.name}")
    return data


def bind_product_verifier(assets, decoder_path):
    assets, decoder_path = map(Path,(assets,decoder_path))
    plan = json.loads(checked(assets/"piano-candidato.json", PLAN_SHA256))
    if plan["operation"] != OPERATION or plan["fieldOrder"] != ["Orion", "M20"]:
        raise ValueError("DECAM_SPFC_FROZEN_PLAN")
    decoder = {"__name__":"decam_pinned_xisf", "__file__":str(decoder_path)}
    exec(compile(checked(decoder_path, DECODER_SHA256),str(decoder_path),"exec"),decoder)
    originals = {}
    for field in plan["fieldOrder"]:
        meta = plan["fields"][field]["fits"]
        expected_name = f"{field}-DECam-r-pilot-epoca.fits"
        if Path(meta["path"]).name != expected_name or decoder["PIN"].get(field) != meta["sha256"]:
            raise ValueError("DECAM_SPFC_INPUT_BINDING")
        original = checked(assets/expected_name,meta["sha256"])
        if len(original) != meta["byteLength"]:
            raise ValueError("DECAM_SPFC_INPUT_SIZE")
        originals[field] = original

    def verify_product(slot, data):
        field = slot.get("field")
        if slot.get("operation") != OPERATION or field not in originals or type(data) is not bytes:
            raise ValueError("DECAM_SPFC_VERIFY_SCOPE")
        product_pin = digest(data)
        proof = decoder["verify"](field,originals[field],data,product_pin)
        if (proof["field"] != field or proof["xisfSha256"] != product_pin or
                proof["inputFitsSha256"] != plan["fields"][field]["fits"]["sha256"] or
                proof["samplesCompared"] != 8376324 or not proof["pixelValuesEqual"] or
                proof["wcsKeywordSamples"] != 1089):
            raise ValueError("DECAM_SPFC_VERIFY_INCOMPLETE")
        return proof

    return verify_product

