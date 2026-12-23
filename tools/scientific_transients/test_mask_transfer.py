from dataclasses import replace
import random
import unittest

from tools.scientific_transients.mask_transfer import Visit, predict_masks


def visit(n, planes):
    ids = tuple(range(3*n+1, 3*n+4))
    return Visit(("cam", "1 1", "section", "data", "trim", 1, len(planes[0])),
                 "bpm", ids, tuple(f"{i:064x}" for i in ids), planes)


class MaskTests(unittest.TestCase):
    def setUp(self):
        self.held = visit(0, (bytes(256),)*3)
        self.train = visit(1, (bytes(range(256)),)*3)

    def test_all_codes(self):
        for flag, skip in [(False, {0}), (True, {0, 2, 8, 10})]:
            expected = bytes(int(i not in skip) for i in range(256))
            for held in (self.held, replace(self.held, masks=(b'\xff'*256,)*3)):
                self.assertEqual(predict_masks(held, (self.train,),
                                               ignore_transient_bits=flag),
                                 (expected, expected))

    def test_oracle(self):
        rng = random.Random(51046)
        for n in range(1, 7):
            pool = [0, 0, 2, 4, 8, 10, 12, 16, 255]
            def sample():
                return tuple(bytes(rng.choices(pool, k=256)) for _ in range(3))
            group = tuple(visit(j+1, sample()) for j in range(n))
            for flag in (True, False):
                def persistent(v, i):
                    skip = (0, 2, 8, 10) if flag else (0,)
                    return all(a[i] not in skip for a in v.masks)
                expected = tuple(bytes(op(persistent(v, i) for v in group)
                                       for i in range(256)) for op in (all, any))
                self.assertEqual(predict_masks(self.held, group,
                                               ignore_transient_bits=flag), expected)

    def test_refusals(self):
        t = self.train
        for changes in (dict(frame_ids=(1, 8, 9)), dict(frame_ids=(7, 7, 8)),
                        dict(image_sha256=self.held.image_sha256),
                        dict(image_sha256=("x",)*3), dict(reference="other"),
                        dict(reference="UNKNOWN"), dict(masks=t.masks[:2]),
                        dict(masks=(bytearray(256),)*3), dict(masks=(b'',)*3),
                        dict(geometry=t.geometry[:5]+(256, 1))):
            with self.assertRaises(ValueError):
                predict_masks(self.held, (replace(t, **changes),),
                              ignore_transient_bits=True)
        for group, flag in [((), True), ((t, t), False), ((t,), 1)]:
            with self.assertRaises(ValueError):
                predict_masks(self.held, group, ignore_transient_bits=flag)
