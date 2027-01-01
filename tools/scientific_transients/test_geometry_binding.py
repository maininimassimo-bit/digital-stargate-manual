"""Synthetic DECam geometry, no images or storage access."""
import copy
import hashlib
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError, encode
from . import test_snapshot_overlap as fixtures
from .geometry_binding import compare_geometry


class GeometryTests(unittest.TestCase):
    def setUp(self):
        f = fixtures.SnapshotTests()
        f.setUp()
        self.raw = f.store.get(f.ledger.key)[0]
        self.selection = fixtures.fingerprint(f.groups)
        self.doc = dict(geometry=[], identities=[])
        for chip, group in enumerate(f.groups, 1):
            ids = [str(3*chip+i) for i in range(3)]
            self.doc['geometry'].append(dict(
                chip=chip, ids=ids, sky=[90, -1.5], xy=[[11, 12]]*3,
                refs=[[f'cal_{chip:02d}.fits']*3 for _ in range(3)]))
            self.doc['identities'].extend(dict(frame, id=i) for frame, i in zip(group, ids))
        self.pin = fixtures.fingerprint(self.doc)

    def call(self, bundle, pin):
        return compare_geometry(
            self.raw, bundle, bundle_sha256=pin, selection_sha256=self.selection,
            snapshot_sha256=hashlib.sha256(self.raw).hexdigest(),
            state_ref=fixtures.ref(1), worker_id=fixtures.ref(2), owner_ref=fixtures.ref(3))

    def test_exact(self):
        result = self.call(encode(self.doc), self.pin)
        self.assertEqual(result['geometryBundleSha256'], self.pin)
        self.assertFalse(result['freezeAuthorized'])
        self.assertFalse(result['separationEstablished'])

    def test_drift(self):
        self.doc['geometry'][5]['xy'][0][1] += 0.1
        with self.assertRaisesRegex(ProtocolError, 'S1_GEOMETRY_PIN'):
            self.call(encode(self.doc), self.pin)

    def test_noncanonical(self):
        for raw in (b'{', b'{"a":1,"a":2}', b'NaN', b'\xff', encode(self.doc)+b' '):
            with self.assertRaisesRegex(ProtocolError, 'S1_GEOMETRY_JSON'):
                self.call(raw, hashlib.sha256(raw).hexdigest())

    def test_structural_errors_even_with_new_bundle_pin(self):
        for key, value in [('chip', 2), ('chip', True), ('sky', [360, 0]),
                           ('ids', ['03', '4', '5']), ('xy', [[2046, 0]]*3),
                           ('refs', [['bad_02.fits']*3]*3), ('xy', [])]:
            doc = copy.deepcopy(self.doc)
            doc['geometry'][0][key] = value
            with self.assertRaises(ProtocolError):
                self.call(encode(doc), fixtures.fingerprint(doc))

    def test_identity_order_and_independent_selection(self):
        frames = self.doc['identities']
        frames.reverse()
        with self.assertRaisesRegex(ProtocolError, 'S1_GEOMETRY_ORDER'):
            self.call(encode(self.doc), fixtures.fingerprint(self.doc))
        frames.reverse()
        frames[1]['sha256'] = 'f'*64
        with self.assertRaisesRegex(ProtocolError, 'S1_SELECTION_PIN'):
            self.call(encode(self.doc), fixtures.fingerprint(self.doc))
