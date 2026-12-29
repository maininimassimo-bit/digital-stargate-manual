import hashlib
import unittest

from tools.pixinsight.local_pilot.broker import ProtocolError
from tools.scientific_transients.origin_inspection import inspect_origin, fingerprint


class Bucket:
    def __init__(self, name, calls):
        self.name = name
        self.calls = calls
        self.hit = self.error = None

    def list_blobs(self, **kwargs):
        self.calls.append((self.name, kwargs))
        yield from ()
        if self.error == len(self.calls):
            raise PermissionError
        if self.hit == len(self.calls):
            yield object()


class InspectionTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.p = Bucket('primary-test', self.calls)
        self.b = Bucket('backup-test', self.calls)
        self.spec = dict(primary=self.p.name, backup=self.b.name,
                         stateRef='1'*32, originSha256='2'*64)
        self.pin = fingerprint(self.spec)

    def check(self):
        return inspect_origin(self.p, self.b, self.spec, binding_sha256=self.pin)

    def test_scopes(self):
        result = self.check()
        self.assertEqual(result, dict(bindingSha256=self.pin, viewsChecked=4,
                         collisionObserved=False, firstUseEstablished=False,
                         historyReconciled=False, writeAuthorized=False))
        key = 'control/transient-confirmatory/' + '1'*32 + '/state-v1.json'
        recovery = 'recovery/' + hashlib.sha256(key.encode()).hexdigest() + '/'
        self.assertEqual(self.calls, [(name, dict(prefix=prefix, timeout=30,
                         retry=None, **{mode: True}))
                         for name, prefix in [(self.p.name, key), (self.b.name, recovery)]
                         for mode in ('versions', 'soft_deleted')])

    def test_hit_or_failure_in_each_view(self):
        for i in range(1, 5):
            for attr, error in [('hit', ProtocolError), ('error', PermissionError)]:
                self.setUp()
                setattr(self.p if i < 3 else self.b, attr, i)
                with self.assertRaises(error):
                    self.check()
                self.assertEqual(len(self.calls), i)

    def test_binding(self):
        for key in self.spec:
            with self.assertRaises(ProtocolError):
                inspect_origin(self.p, self.b, dict(self.spec, **{key: '3'*len(self.spec[key])}),
                               binding_sha256=self.pin)
        with self.assertRaises(ProtocolError):
            inspect_origin(self.b, self.p, self.spec, binding_sha256=self.pin)
        self.spec['backup'] = self.p.name
        with self.assertRaises(ProtocolError):
            inspect_origin(self.p, self.p, self.spec, binding_sha256=fingerprint(self.spec))
        self.assertEqual(self.calls, [])
