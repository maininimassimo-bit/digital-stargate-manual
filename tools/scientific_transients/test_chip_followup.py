import hashlib
import json
import unittest

from tools.scientific_transients.chip_followup import review


def sample():
    return {
        "pins": {str(n): str(n)*64 for n in range(1, 5)},
        "scientificAcceptance": False,
        "rows": [{"ref": r, "obs": o, "peaks": [{"position": [1, 2], "score": 8}]}
                 for r in (2, 1) for o in (4, 3)],
    }


def run_case(data, refs=None):
    raw = data if type(data) is bytes else json.dumps(data).encode()
    return review(raw, hashlib.sha256(raw).hexdigest(), refs or [1, 2], 3, 4, 1)


class ChipFollowUp(unittest.TestCase):
    def test_order_and_stability(self):
        report = run_case(sample())
        self.assertEqual(report["stability"]["groups"][0]["ranks"], [1]*4)
        self.assertEqual(report["stability"]["layout"], [[1, 3], [1, 4], [2, 3], [2, 4]])
        for i, group in enumerate(report["followUp"], 1):
            self.assertEqual(group["association"]["reference"], i)
            self.assertEqual([v["frame"] for v in group["retained"]], [3, 4])
            self.assertTrue(all(v["temporalFlag"] is None for v in group["retained"]))
        self.assertFalse(any(report[k] for k in (
            "scientificAcceptance", "externalSubmission", "automaticRejection")))

    def test_empty_second_retains_singleton(self):
        data = sample()
        data["rows"][0]["peaks"] = []
        report = run_case(data, [2])
        self.assertIsNone(report["stability"])
        row, = report["followUp"][0]["retained"]
        self.assertEqual(row["status"], "UNMATCHED")

    def test_reject_ambiguous_source(self):
        with self.assertRaisesRegex(ValueError, "SOURCE_DIGEST"):
            review(b"{}", "0"*64, [1], 3, 4, 1)
        with self.assertRaisesRegex(ValueError, "DUPLICATE_KEY"):
            run_case(b'{"rows":[],"rows":[]}')
        for refs in ([True], [1, 1], [4], [1, 2, 5]):
            with self.assertRaises(ValueError):
                run_case(sample(), refs)
        for mutate in (
            lambda d: d["rows"].pop(),
            lambda d: d["rows"].append(d["rows"][0]),
            lambda d: d["pins"].pop("1"),
            lambda d: d["pins"].update({"2": "1"*64}),
            lambda d: d.update(scientificAcceptance=0),
            lambda d: d["rows"][0]["peaks"][0].update(score=float("nan")),
        ):
            data = sample()
            mutate(data)
            with self.assertRaises(ValueError):
                run_case(data)
