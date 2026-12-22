import unittest

from tools.scientific_transients.motion_support import peak_supported, unsupported_peaks
from tools.scientific_transients.motion_six import predict_six, associate_six


class SupportTests(unittest.TestCase):
    def test_every_location(self):
        for width in (3, 9):
            stamp = [[True]*width for _ in range(width)]
            self.assertTrue(peak_supported(stamp, width))
            for y in range(width):
                for x in range(width):
                    stamp[y][x] = False
                    if x == y == width//2:
                        with self.assertRaisesRegex(ValueError, "INVALID_PEAK"):
                            peak_supported(stamp, width)
                    else:
                        self.assertFalse(peak_supported(stamp, width))
                    stamp[y][x] = True

    def test_invalid_inputs(self):
        for value, size in [([], 3), ([[True]*3]*3, 9), ([], True),
                            ([[False, True, 1]]*3, 3), ([[True]*2]*3, 3)]:
            with self.assertRaises(ValueError):
                peak_supported(value, size)

    def test_actual_associations(self):
        times = tuple(range(10))
        frames = [((str(i), i*3000000, 0),) for i in times]
        tracks = predict_six(frames[:6], times)
        epochs = tuple(zip(times[6:], frames[6:]))
        matches = associate_six(tracks, epochs)
        keys, = matches
        stamps = {str(i): [[True]*3 for _ in range(3)] for i in times}
        self.assertEqual(unsupported_peaks(keys, matches[keys], stamps, 3), ())
        for key in ('3', '9'):
            stamps[key][1][2] = False
        self.assertEqual(unsupported_peaks(keys, matches[keys], stamps, 3), ('3', '9'))
        crowded = epochs[:-1] + ((9, frames[9]+(('other', 27000001, 0),)),)
        ambiguous = associate_six(tracks, crowded)
        for hits in (ambiguous[keys], ((),), (), (('0',),), (('unknown',),)):
            with self.assertRaises(ValueError):
                unsupported_peaks(keys, hits, stamps, 3)
        self.assertEqual(len(ambiguous[keys][-1]), 2)
