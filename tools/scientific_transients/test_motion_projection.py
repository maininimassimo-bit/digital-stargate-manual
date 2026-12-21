import unittest

from tools.scientific_transients.motion_forecast import associate, predict
from tools.scientific_transients.motion_projection import project_selected


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.keys = ("a:5:5", "b:5:5", "c:5:5")
        self.frames = [[(k, 2*t-9, 6-t)] for k, t in zip(self.keys, (0, 3, 10))]
        self.args = (self.frames, (0, 3, 10), [self.keys])

    def test_fixed_detector_pixel_does_not_veto_motion(self):
        for t in (1, 7, 11):
            result = project_selected(*self.args, t)
            self.assertEqual(associate(result, [("d:5:5", 2*t-9, 6-t)], 0),
                             {self.keys: ("d:5:5",)})

    def test_predict_agreement_with_nonzero_residual(self):
        self.frames[1][0] = (self.keys[1], -4, 4)
        self.assertEqual(project_selected(*self.args, 15),
                         predict(self.frames, (0, 3, 10, 15), 1, 30, 2))

    def test_no_match_and_ambiguity_preserved(self):
        result = project_selected(*self.args, 7)
        self.assertEqual(associate(result, [("d", 0, 0)], 1)[self.keys], ())
        self.assertEqual(associate(result, [("z", 5, 0), ("d", 5, -2)], 1)[self.keys],
                         ("d", "z"))

    def test_invalid_times(self):
        for t in (-1, 0, 3, 10, True, 2.5, 10**16+1):
            with self.assertRaises(ValueError):
                project_selected(*self.args, t)

    def test_selection_binding(self):
        self.assertEqual(project_selected(self.frames, self.args[1], [], 7), ())
        for triples in ([self.keys]*2, [self.keys[::-1]], [("a", "b", "c")], [None]):
            with self.assertRaises(ValueError):
                project_selected(self.frames, self.args[1], triples, 7)

    def test_reused_key(self):
        self.frames[2].append(self.frames[1][0])
        with self.assertRaises(ValueError):
            project_selected(*self.args, 7)
