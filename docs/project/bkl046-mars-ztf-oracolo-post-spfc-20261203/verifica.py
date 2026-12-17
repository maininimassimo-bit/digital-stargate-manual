import copy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


INTEGRATED = "1ef111cbeaa1b312c3e96afcead22e8bcde65935fa1330ced7d9cf70299b455a"
READER = "84c509aea5ad9d28d5851e03c7dfc96188cb13f4214aa7c988e3a23a2749a8a4"
SCHEMA = "BKL046_ZTF_POST_SPFC_PAIRED_V1"


def prepare_reader(integrated, reader, registration, settings, np):
    raw = integrated.read_bytes()
    if sha256(raw).hexdigest() != INTEGRATED:
        raise ValueError("Pinned integrated oracle differs")
    scope = {"__name__": "pinned_integrated", "__file__": str(integrated)}
    exec(compile(raw, str(integrated), "exec"), scope)
    exact = scope["exact"]

    def stage_reader(path, pin):
        source = exact(path, pin)
        if path != reader or pin != READER:
            return source
        boundary = '        quality,_=pixels(source/f"{field}-dq.fits",exposure[field]["mask"])'
        source = scope["change"](source, boundary, boundary + """
        stage,stage_header=product(directory,tokens["postSpfc"])
        if (stage.shape!=base.shape or not np.isfinite(stage).all()
                or stage_header.get("BUNIT")!="DN"):
            raise ValueError("POST_SPFC_REFERENCE_FORMAT")
        wcs_error(header,stage_header,base.shape)
        base,header=stage,stage_header""")
        return source

    scope["exact"] = stage_reader
    return scope["load_reader"](reader, registration, settings, np)


def measure(compare, store, directory, contract):
    if contract.get("schema") != SCHEMA or contract.get("stage") != "POST_SPFC_BEFORE_MGC":
        raise ValueError("POST_SPFC_STAGE_REQUIRED")
    leaves = [row[label]["file"].casefold() for row in contract["fields"].values()
              for label in ("postSpfc", "identity", "treatment")]
    if len(leaves) != 6 or len(set(leaves)) != 6:
        raise ValueError("POST_SPFC_DISTINCT_PRODUCTS_REQUIRED")
    standard = {"schema": "BKL046_ZTF_FITS_PAIRED_v1", "fields": contract["fields"]}
    result = compare(store, directory, standard)
    result["referenceStage"] = contract["stage"]
    result["stageReferenceSha256"] = {field: row["postSpfc"]["sha256"]
                                        for field, row in contract["fields"].items()}
    return result


def fixture(store, runtime, protocol, scratch, integrated, reader, registration, out):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    spec = json.loads(protocol.read_bytes())
    original_spec = integrated.with_name("protocollo.json").read_bytes()
    if sha256(original_spec).hexdigest() != spec["integratedProtocolSha256"]:
        raise ValueError("Pinned oracle settings differ")
    compare = prepare_reader(integrated, reader, registration, json.loads(original_spec), np)
    with tempfile.TemporaryDirectory(prefix="BKL046-stage-pair-", dir=scratch) as name:
        folder = Path(name)
        contract = dict(schema=SCHEMA, stage="POST_SPFC_BEFORE_MGC", fields={})
        gain, zero = spec["encodingGainDn"], spec["encodingZeroDn"]
        encoded_unit = "BKL046 NUMERICAL FIXTURE"
        reference_identity = None

        def emit(leaf, values, header, unit):
            target = folder / leaf
            header = header.copy()
            header["BUNIT"] = unit
            image = fits.PrimaryHDU(np.asarray(values, dtype=np.float32), header=header)
            image.add_checksum(when="2026-12-03T00:00:00")
            image.writeto(target)
            return dict(file=leaf, sha256=sha256(target.read_bytes()).hexdigest(), byteLength=target.stat().st_size)

        for field in spec["fields"]:
            path = store / "BKL046-MARS-ZTF-coppia-continua-v1-input" / f"{field}-sci.fits"
            source, header = fits.getdata(path, header=True, memmap=False)
            stage = (source.astype(np.float64) * spec["spfcFixtureGain"] + spec["spfcFixtureOffsetDn"]).astype(np.float32)
            treated = stage.astype(np.float64) * (1 + spec["mgcFixtureGain"]) + spec["mgcFixtureOffsetDn"]
            stage_component = emit(f"{field}-stage.fits", stage, header, "DN")
            identity = emit(f"{field}-identity.fits", (stage.astype(np.float64) - zero) / gain, header, encoded_unit)
            treatment = emit(f"{field}-treatment.fits", (treated - zero) / gain, header, encoded_unit)
            contract["fields"][field] = dict(postSpfc=stage_component, identity=identity, treatment=treatment,
                                            encodedUnit=encoded_unit, dnPerEncodedUnit=gain, dnAtEncodedZero=zero)
            if field == spec["fields"][0]:
                reference_identity = emit("unprocessed-identity.fits", (source.astype(np.float64)-zero)/gain,
                                          header, encoded_unit)

        def refuse(label, edit, expected):
            altered = copy.deepcopy(contract)
            edit(altered)
            try:
                measure(compare, store, folder, altered)
            except ValueError as exc:
                if expected not in str(exc):
                    raise
            else:
                raise ValueError(f"{label} was accepted")
            return label

        first = spec["fields"][0]
        a = refuse("RAW_IDENTITY", lambda doc: doc["fields"][first].update(identity=reference_identity),
                   "Identity FITS does not reproduce")
        b = refuse("WRONG_STAGE", lambda doc: doc.update(stage="ARCHIVE_SCI"), "POST_SPFC_STAGE_REQUIRED")
        c = refuse("ALTERED_REFERENCE_PIN", lambda doc: doc["fields"][first]["postSpfc"].update(sha256="0"*64),
                   "Pin differs")
        d = refuse("ALIASED_PRODUCT", lambda doc: doc["fields"][first].update(
            treatment=doc["fields"][first]["identity"]), "POST_SPFC_DISTINCT_PRODUCTS_REQUIRED")
        actual = measure(compare, store, folder, contract)
        for field, observed in actual["results"].items():
            stats = observed["pixelRegistration"]
            if abs(stats["medianEstimatedGainPercent"] - 100 * spec["mgcFixtureGain"]) > .01:
                raise ValueError(f"Gain fixture differs: {field}")
            if max(abs(x) for x in stats["medianEstimatedShiftPx"]) > .003:
                raise ValueError(f"Identity shift fixture differs: {field}")
    record = dict(schema="BKL046_ZTF_POST_SPFC_PAIRED_FIXTURE_V1", results=actual, rejected=[a, b, c, d],
                  protocolSha256=sha256(protocol.read_bytes()).hexdigest(), syntheticFITS=True,
                  nativeExecutions=0, scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    fixture(*(Path(x) for x in sys.argv[1:]))
