import ctypes
import hashlib
from tools.scientific_transients import campaign_evidence as win
import os
from pathlib import Path
import tempfile
import unittest

from tools.scientific_transients.campaign_evidence import release_guard


@unittest.skipUnless(os.name == 'nt', 'Windows handle sharing')
class Evidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'record.json'
        self.path.write_bytes(b'{}')
        self.pins = {self.path: hashlib.sha256(b'{}').hexdigest()}

    def test_share_and_cleanup(self):
        with release_guard(self.root, self.pins) as verify:
            for access in (0x40000000, 0x10000):  # GENERIC_WRITE, DELETE
                handle = win.op(str(self.path), access, 7, None, 3, 0, None)
                if handle != ctypes.c_void_p(-1).value:
                    win.close(handle)
                    self.fail('unexpected write or delete access')
                self.assertEqual(ctypes.get_last_error(), 32)
            verify()
        self.path.unlink()

    def test_prior_writer(self):
        with self.path.open('r+b'):
            with self.assertRaises(OSError) as exc:
                with release_guard(self.root, self.pins):
                    self.fail()
            self.assertEqual(exc.exception.winerror, 32)

    def test_changed_and_linked(self):
        self.path.write_bytes(b'[]')
        with self.assertRaises(ValueError):
            with release_guard(self.root, self.pins):
                self.fail()
        self.path.write_bytes(b'{}')
        os.link(self.path, self.root / 'alias')
        with self.assertRaises(ValueError):
            with release_guard(self.root, self.pins):
                self.fail()
