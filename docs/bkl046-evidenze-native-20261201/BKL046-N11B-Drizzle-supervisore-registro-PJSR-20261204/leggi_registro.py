"""Verify the sealed PJSR transcript in addition to the owned window."""
from hashlib import sha256
import json


MAX_BYTES = 262144
TAG = "DSG_N11B_"
FIELDS = {"schema", "mode", "binding", "receiptSha256", "transcriptSha256", "transcriptBytes"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "N11B_PJSR_LOG_DUPLICATE_KEY")
        result[key] = value
    return result


def verify_log(raw, seal_raw, binding, receipt, check_markers):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES and b"\x00" not in raw,
         "N11B_PJSR_LOG_BYTES")
    need(type(seal_raw) is bytes and 0 < len(seal_raw) <= 8192, "N11B_PJSR_LOG_SEAL")
    try:
        log = raw.decode("utf-8-sig")
        seal = json.loads(seal_raw.decode("utf-8"), object_pairs_hook=unique_fields)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("N11B_PJSR_LOG_ENCODING") from error
    need(type(seal) is dict and set(seal) == FIELDS and seal["schema"] == "BKL046_N11B_CONSOLE_EVIDENCE_V1"
         and seal["mode"] == "NATIVE_CAPTURE" and type(seal["binding"]) is dict,
         "N11B_PJSR_LOG_SEAL")
    expected = json.dumps(binding, sort_keys=True, separators=(",", ":"), allow_nan=False)
    actual = json.dumps(seal["binding"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    need(actual == expected, "N11B_PJSR_LOG_BINDING")
    receipt_pin = digest(receipt)
    need(type(seal["transcriptBytes"]) is int and seal["transcriptBytes"] == len(raw)
         and seal["transcriptSha256"] == digest(raw) and seal["receiptSha256"] == receipt_pin,
         "N11B_PJSR_LOG_DIGEST")
    markers = []
    for line in log.replace("\r\n", "\n").split("\n"):
        index = line.find(TAG)
        if index < 0:
            continue
        need(index <= 128 and line.count(TAG) == 1 and
             all(char.isprintable() or char == "\t" for char in line[:index]), "N11B_PJSR_LOG_PREFIX")
        markers.append(line[index:])
    check_markers("\n".join(markers), binding["reservation"], binding["entrySha256"], receipt_pin)
    return dict(transcriptSha256=digest(raw), sealSha256=digest(seal_raw), transcriptBytes=len(raw),
                receiptSha256=receipt_pin)
