from pathlib import Path
import sys

source, baseline, destination = map(Path, sys.argv[1:])
destination.mkdir(exist_ok=False)

def change(raw, old, new):
    assert raw.count(old) == 1, old
    return raw.replace(old, new)

factory = (source / "probe_parent_factory.py").read_text(encoding="utf-8")
factory = change(factory, "from pathlib import Path", """from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile""")
factory = change(factory, "class CompleteRuntimeSourceStore(probe_evidence.ProbeEvidenceStore):", "class CompleteRuntimeSourceStore(PermitEvidenceStore):")
factory = change(factory, "self.effects_permit=probe_entry.EffectsPermit(probe_entry.render_entry,root,scope,publish_effects)", """def publish_bound(operation, token, verify):
                store = self.providers.store
                store._guard()
                need(operation == store.root, 'PERMIT_ORIGINAL_ROOT')
                identity = publish_effects(operation, token, verify, store.permit_root_identity)
                store.adopt_permit(identity, token)
            self.effects_permit=probe_entry.EffectsPermit(probe_entry.render_entry,root,scope,publish_bound)""")
factory = change(factory, "def publish_effects(operation, value, verify):", '''class PermitEvidenceStore(probe_evidence.ProbeEvidenceStore):
    """Require the exact published permit through retention and archival."""

    def claim_once(self, root, binding):
        super().claim_once(root, binding)
        files = WindowsFiles()
        with permit_directory(files, self.root) as directory:
            self._guard()
            self.permit_root_identity = files.identity(directory)
        return self

    def adopt_permit(self, identity, token):
        try:
            self._guard()
            name = probe_entry.FINAL
            need(name not in self.records and not hasattr(self, "_permit_identity"), "PERMIT_ALREADY_ADOPTED")
            self._permit_identity = identity
            self._permit_pin = probe_evidence.pin(token)
            target = self.root / name
            with self._hold_permit():
                metadata = probe_evidence.signature(target)
                self.records[name] = dict(path=target.as_posix(), signature=list(metadata), **self._permit_pin)
        except BaseException as error:
            self._fail(error)
            raise

    @contextmanager
    def _hold_permit(self):
        self._guard()
        files = WindowsFiles()
        with permit_directory(files, self.root) as directory:
            need(files.identity(directory) == self.permit_root_identity, "PERMIT_PREPARED_DIRECTORY")
            with files.reader(self.root / probe_entry.FINAL) as (handle, stream):
                metadata, raw = files.snapshot(handle, stream)
                need(metadata[0] == self._permit_identity and
                     probe_evidence.pin(raw) == self._permit_pin, "PERMIT_ORIGINAL_FILE")
                yield

    def retain_once(self, records):
        with self._hold_permit():
            expected = dict(path=(self.root / probe_entry.FINAL).as_posix(), **self._permit_pin)
            need(records.count(expected) == 1, "PERMIT_REQUIRED_RETENTION_ROW")
            return super().retain_once(records)

    def verify_retained(self, retained):
        with self._hold_permit():
            return super().verify_retained(retained)

    def snapshot_after_exit_once(self, retained, source_bytes, external_bytes, *, verify_original_exit):
        try:
            with self._hold_permit():
                proof = super().snapshot_after_exit_once(
                    retained, source_bytes, external_bytes, verify_original_exit=verify_original_exit)
                archive = Path(proof["capsule"]) / "operation-prefinal.zip"
                raw = self.evidence.read_regular(archive, archive.parent, limit=268435456)
                need(probe_evidence.pin(raw) == dict(sha256=proof["zipSha256"], byteLength=proof["zipBytes"]),
                     "PERMIT_ARCHIVE_CHANGED")
                with ZipFile(BytesIO(raw)) as zipped:
                    leaf = "operation/" + probe_entry.FINAL
                    rows = [row for row in zipped.infolist() if row.filename.casefold() == leaf.casefold()]
                    need(len(rows) == 1 and rows[0].filename == leaf and
                         rows[0].file_size == self._permit_pin["byteLength"], "PERMIT_ARCHIVE_MEMBER")
                    need(probe_evidence.pin(zipped.read(rows[0])) == self._permit_pin, "PERMIT_ARCHIVE_BYTES")
                return proof
        except BaseException as error:
            self._fail(error)
            raise


@contextmanager
def permit_directory(files, path):
    primary = None
    try:
        with files.directory(path) as handle:
            try:
                yield handle
            except BaseException as error:
                primary = error
                raise
    except BaseException as error:
        if primary is not None and error is not primary:
            primary.add_note(f"PERMIT_DIRECTORY_CLOSE: {error!r}")
            raise primary from None
        raise


def publish_effects(operation, value, verify, prepared_identity):''')
factory = change(factory, """    with files.directory(operation.parent), files.directory(operation) as directory:
        identifier = files.identity(directory)
        if verify() is not True:
            raise ValueError("PERMIT_BEFORE_STAGE")""", """    with permit_directory(files, operation.parent), permit_directory(files, operation) as directory:
        need(files.identity(directory) == prepared_identity, "PERMIT_PREPARED_DIRECTORY")
        if verify() is not True:
            raise ValueError("PERMIT_BEFORE_STAGE")""")
factory = change(factory, """        renamed = False
        try:""", """        renamed = False
        primary = None
        try:""")
factory = change(factory, "files.identity(directory) != identifier", "files.identity(directory) != prepared_identity")
factory = change(factory, """        finally:
            try:
                if not renamed:
                    remove = c.c_ubyte(1)
                    if not files.set_info(handle, 4, c.byref(remove), c.sizeof(remove)):
                        raise c.WinError(c.get_last_error())
            finally:
                if not files.close_handle(handle):
                    raise c.WinError(c.get_last_error())""", """        except BaseException as error:
            primary = error
            raise
        finally:
            cleanup = []
            if not renamed:
                remove = c.c_ubyte(1)
                if not files.set_info(handle, 4, c.byref(remove), c.sizeof(remove)):
                    cleanup.append(("PERMIT_STAGE_DISPOSITION", c.WinError(c.get_last_error())))
            if not files.close_handle(handle):
                cleanup.append(("PERMIT_STAGE_CLOSE", c.WinError(c.get_last_error())))
            if primary is not None:
                for phase, error in cleanup:
                    primary.add_note(f"{phase}: {error!r}")
            elif cleanup:
                phase, error = cleanup[0]
                error.add_note(phase)
                raise error""")
providers = (baseline / "probe_providers.py").read_text(encoding="utf-8")
providers = change(providers, """                target=self.permanent_root/'operation-prefinal.zip';self.primitives.exports['write_exclusive'](target,raw,owner=self)""", """                archive_pin=pin(archive,raw)
                need(archive_pin['sha256']==proof['zipSha256'] and archive_pin['byteLength']==proof['zipBytes'],'PREFINAL_ARCHIVE_CHANGED')
                target=self.permanent_root/'operation-prefinal.zip';self.primitives.exports['write_exclusive'](target,raw,owner=self)""")
for name, raw in (("probe_parent_factory.py", factory), ("probe_providers.py", providers)):
    compile(raw, name, "exec")
    (destination / name).write_bytes(raw.encode("utf-8"))
