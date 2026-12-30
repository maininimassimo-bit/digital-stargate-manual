"""No cloud credentials or live buckets. Exercise the shared storage boundary."""
import sys
import unittest
from types import ModuleType
from unittest.mock import Mock, patch

from tools.scientific_registry.ingestion_storage import BackedUpStore, Conflict, GCSStore
from tools.scientific_transients.queue import TransientQueue


class Missing(Exception):
    pass


class Changed(Exception):
    pass


class GenerationTest(unittest.TestCase):
    def setUp(self):
        exceptions = ModuleType("google.api_core.exceptions")
        exceptions.NotFound = Missing
        exceptions.PreconditionFailed = Changed
        self.enterContext(patch.dict(sys.modules, {exceptions.__name__: exceptions}))
        self.primary = GCSStore.__new__(GCSStore)
        self.primary.bucket = Mock()
        self.blob = self.primary.bucket.blob.return_value
        self.blob.generation = "12"
        self.blob.download_as_bytes.return_value = b"data"

    def test_initial_absence(self):
        self.blob.reload.side_effect = Missing
        self.assertEqual(self.primary.get("key"), (None, 0))
        self.blob.download_as_bytes.assert_not_called()

    def test_success(self):
        self.assertEqual(self.primary.get("key"), (b"data", 12))
        self.blob.download_as_bytes.assert_called_once_with(if_generation_match=12, timeout=120)

    def test_changed_metadata(self):
        self.blob.reload.side_effect = Changed
        with self.assertRaises(Conflict):
            self.primary.get("key")
        self.blob.download_as_bytes.assert_not_called()

    def test_lost_generation_never_initializes_queue(self):
        for error in (Missing, Changed):
            with self.subTest(error=error):
                self.blob.reset_mock()
                self.blob.download_as_bytes.side_effect = error
                backup = Mock()
                queue = TransientQueue(BackedUpStore(self.primary, backup), "a"*32)
                with self.assertRaisesRegex(Conflict, "STORAGE_CONFLICT"):
                    queue.register(dict(bindingRef="1"*32, inputRef="2"*32, referenceRef="3"*32,
                                        algorithmRef="4"*32, contractRef="5"*32))
                self.blob.reload.assert_called_once()
                self.blob.download_as_bytes.assert_called_once_with(if_generation_match=12, timeout=120)
                self.blob.upload_from_string.assert_not_called()
                backup.put.assert_not_called()
