"""Check exact bounds against brute force and reuse the pinned XISF preflight."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import runpy
import sys
import tempfile

from inviluppo import BINDINGS, Envelope, SCHEMA, evaluate, preflight


@contextmanager
def refused(code):
    try:
        yield
    except ValueError as exc:
        assert str(exc) == code, str(exc)
    else:
        raise AssertionError(f"Unexpected acceptance: {code}")


def exhaustive():
    generator = Random(621)
    for _ in range(160):
        values = [(generator.randrange(1, 200), generator.randrange(1, 30)) for _ in range(80)]
        rows = [(n, n+1, Fraction(a), Fraction(a+b)) for n, (a, b) in enumerate(values)]
        duration = generator.randrange(1, 20)
        error = generator.randrange(0, 10)
        midpoint = generator.randrange(10, 50)
        limits = range(midpoint-error, midpoint+error+1)
        low = min(sum(r[2] for r in rows[t:t+duration]) for t in limits)/duration
        high = max(sum(r[3] for r in rows[t:t+duration]) for t in limits)/duration
        assert Envelope(rows).means(midpoint, duration, error)[:2] == (low, high)
    example = Envelope([(0, 7, Fraction(1), Fraction(2)), (7, 11, Fraction(5), Fraction(6)),
                        (11, 23, Fraction(3), Fraction(4))])
    assert example.means(8, 4, 3)[:2] == (Fraction(3), Fraction(6))
    return 161


def stamp(point):
    return point.isoformat().replace("+00:00", "Z")


def encoded(document):
    raw = json.dumps(document, sort_keys=True).encode()
    return raw, sha256(raw).hexdigest()


def fixture(root, module):
    attestations = dict(zip(BINDINGS, ("a"*64, "b"*64, "c"*64)))
    plan = dict(exposureSeconds=["1", "2", "3"], pairMaxSeparationSeconds=20, filter="Green",
                cameraIdentityAttestationSha256="a"*64, maxMonitorIntervalSeconds="1",
                maxWithinExposureDriftPpm="1100", maxWithinPairDifferencePpm="1010",
                maxBetweenExposureSpanPpm="1100", maxClockOffsetSeconds="0.1", **attestations)
    sessions, logs, documents = [], {}, []
    for index in range(2):
        levels, intervals = [], []
        for seconds in (1, 2, 3):
            block = {f"{kind.lower()}Pairs": [[module["create"](root, index, seconds, kind, slot)
                                               for slot in (0, 1)]] for kind in ("FLAT", "DARK")}
            for pairs in block.values():
                for item in pairs[0]:
                    with (root/item["relative"]).open("r+b") as output:
                        output.truncate(4096+11888640)
            levels.append(dict(seconds=str(seconds), **block))
            begin = datetime(2026, 12, 4, 8+index, seconds, tzinfo=timezone.utc)
            for i in range(-1, seconds+2):
                intervals.append(dict(startUtc=stamp(begin+timedelta(seconds=i)),
                    endUtc=stamp(begin+timedelta(seconds=i+1)), lowerSignal="999.5", upperSignal="1000.5"))
        doc = dict(schema=SCHEMA, intervals=intervals, maxClockOffsetSeconds="0.1", **attestations)
        raw, digest = encoded(doc)
        sessions.append(dict(levels=levels, cameraIdentityAttestationSha256="a"*64,
                             illuminationLogSha256=digest))
        logs[digest] = raw
        documents.append(doc)
    return plan, sessions, logs, documents


def integrations():
    prior = Path(__file__).resolve().parent.parent/"BKL051-F06-ingresso-calibrazione-controllata-20261204"
    for name, pin in (("ingresso.py", "f39799ea50cb488c2f60e5027a1c5856fcaa4169a6cf5a44c6b04061fa21a818"),
                      ("collauda.py", "73f3d219f1a1467eb8b42ace7bd2aefcd4dcf1aa3e3313585717e24d33737148")):
        assert sha256((prior/name).read_bytes()).hexdigest() == pin
    module = runpy.run_path(str(prior/"collauda.py"))
    assert sha256(module["READER"].read_bytes()).hexdigest() == module["PIN"]
    reader = runpy.run_path(str(module["READER"]))["header"]
    with tempfile.TemporaryDirectory(prefix="f06-monitor-envelope-") as directory:
        root = Path(directory)
        plan, sessions, logs, docs = fixture(root, module)

        def run(rs=sessions, cfg=plan, log=logs):
            return preflight(root, rs, cfg, reader, module["VALIDATE"], log)

        result = run()
        assert result["headerPreflight"]["headersVerified"] == 24
        assert all(r["flatsChecked"] == 6 and r["conservativeSessionSpanPpm"].startswith("1000.500")
                   for r in result["monitorResults"])

        def altered(doc):
            rs, log = deepcopy(sessions), dict(logs)
            raw, digest = encoded(doc)
            rs[0]["illuminationLogSha256"] = digest
            log[digest] = raw
            return rs, log

        for field in BINDINGS:
            doc = deepcopy(docs[0])
            doc[field] = "0"*64
            rs, log = altered(doc)
            with refused("F06_ENVELOPE_ATTESTATION"):
                run(rs, log=log)
        doc = deepcopy(docs[0])
        doc["maxClockOffsetSeconds"] = "0"
        rs, log = altered(doc)
        with refused("F06_ENVELOPE_CLOCK_BOUND"):
            run(rs, log=log)
        doc = deepcopy(docs[0])
        doc["intervals"].pop(0)  # nominal window remains covered, its clock envelope does not
        rs, log = altered(doc)
        with refused("F06_ENVELOPE_COVERAGE"):
            run(rs, log=log)
        doc = deepcopy(docs[0])
        doc["intervals"][0]["upperSignal"] = "1002"
        rs, log = altered(doc)
        with refused("F06_ENVELOPE_WITHIN"):
            run(rs, log=log)
        with refused("F06_ENVELOPE_PAIR_DIFFERENCE"):
            run(cfg=dict(plan, maxWithinPairDifferencePpm="999"))
        with refused("F06_ENVELOPE_SESSION_SPAN"):
            run(cfg=dict(plan, maxBetweenExposureSpanPpm="1000"))
        with refused("F06_ENVELOPE_LOG_MISSING"):
            run(log={})
        doc = deepcopy(docs[0])
        doc["intervals"][1] = dict(doc["intervals"][0])
        rs, log = altered(doc)
        with refused("F06_ENVELOPE_ORDER"):
            run(rs, log=log)
        raw, _ = encoded(docs[0])
        raw = raw[:-1] + b', "schema":"duplicate"}'
        with refused("F06_ENVELOPE_JSON_DUPLICATE"):
            evaluate(raw, dict(sessions[0], illuminationLogSha256=sha256(raw).hexdigest()), plan, {})
    return result


if __name__ == "__main__":
    report = dict(exactChecks=exhaustive(), integration=integrations(), refusals=11,
                  syntheticXisfFixtures=True, physicalMonitorQualification=False)
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, sort_keys=True, indent=2), file=out)
