"""Production factory candidate for the unchanged verified R6 bootstrap.

No automatic entry. The original root must own actual ordinary admission before
prepare. This module has no fixture switch, lease writer, process adoption or UI
automation. Real CUA evidence is consumed only through the owned UI contracts.
"""
import copy,datetime,hashlib,json,subprocess,sys,threading
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from tools.scientific_transients import native_verified_bootstrap as canonical
from tools.scientific_transients.launch_custody import OriginalLaunchCustody
from .launch_custody import OriginalJobProcess
from .parent_handoff import read_reviewed_seconds
from .parent_handoff import attach_to_parent
from tools.scientific_transients import probe_runtime_pins as pins
import ctypes as c, secrets
from ctypes import wintypes as w
from tools.scientific_transients.release_custody import WindowsFiles
from tools.scientific_transients import probe_source_guard as sg
from tools.scientific_transients import primitive_binding,evidence_binding,probe_storage_contract
from tools.scientific_transients import probe_session,probe_providers,probe_evidence,probe_entry,probe_receipt,probe_observation,probe_ui_capture
from tools.scientific_transients import probe_ui_contract,probe_ui_bindings,probe_original_exit,probe_own_admission

W=Path('O:/dsg-shared-runtime-v3');COMMON=Path('K:/DigitalStarGate/pixinsight-coordination-20261114-r1')
EXE='C:/Program Files/PixInsight/bin/PixInsight.exe'
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_FACTORY_'+why)
def raw_pin(path,raw):return dict(path=Path(path).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),byteLength=len(raw))
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def reader_module():
    from tools.scientific_transients import probe_legacy_scope as legacy
    need('scope' not in sys.modules,'NO_PREPOPULATED_SCOPE_ALIAS');sys.modules['scope']=legacy
    try:
        from tools.scientific_transients import probe_legacy_reader as reader
    finally:del sys.modules['scope']
    return reader

def current_owned_window(process,held):
    identity=held.identity();before=held.observe()
    need(before['identityTrusted'] is True and before['processObservation']=='HELD_RUNNING','ORIGINAL_LIVE_BEFORE_WINDOW_QUERY')
    pid=int(identity['nativeProcessId']);need(type(process.pid) is int and process.pid==pid,'ORIGINAL_WINDOW_PID')
    script="[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false);$ErrorActionPreference='Stop';$p=Get-Process -Id "+str(pid)+" -ErrorAction Stop;[pscustomobject]@{ProcessId=$p.Id;MainWindowHandle=$p.MainWindowHandle.ToInt64();Path=$p.Path}|ConvertTo-Json -Compress"
    result=subprocess.run(['C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-Command',script],check=True,capture_output=True,text=True,encoding='utf-8',timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    value=json.loads(result.stdout,object_pairs_hook=probe_own_admission.pairs)
    need(type(value) is dict and set(value)=={'ProcessId','MainWindowHandle','Path'} and type(value['ProcessId']) is int and value['ProcessId']==pid and type(value['MainWindowHandle']) is int and 0<=value['MainWindowHandle']<2**64 and type(value['Path']) is str and Path(value['Path'])==Path(EXE),'CURRENT_OWN_WINDOW_METADATA')
    need(held.identity()==identity and held.observe()==before,'ORIGINAL_CHANGED_DURING_WINDOW_QUERY')
    return dict(pid=pid,mainWindowHandle=value['MainWindowHandle'],identityTrusted=True)

def native_job_argv(image, entry):
    return [image,'-n','--automation-mode','--no-startup-scripts','--no-startup-check-updates','-r='+entry]


def job_start_callbacks(factory, argv):
    def spawn(executable, entry, work):
        factory.ui.mark_launch_intent_once()
        return factory._launch_custody.spawn_original_once(factory._job_process.create_suspended_once,
                                                          argv(executable,entry),work)

    def verify_after_capture(process):
        need(process is factory._job_process and process is factory.session.process,'ORIGINAL_JOB_PROCESS')
        factory.effects_permit.grant(factory.session,process,factory._launch_custody)
        need(factory.effects_permit._published is True,'ORIGINAL_PERMIT_NOT_PUBLISHED')
        factory._require_job_execution()
        process.resume_once(factory.session.held)

    return spawn,verify_after_capture


class VerifiedProbeFactory:
    """Retain every partial original component before the next operation."""
    def __init__(self,bootstrap,*,launch_custody,launch_claim,job_handle,execution_anchor,
                 require_execution):
        need(type(bootstrap) is canonical.BootstrapSession,'EXACT_CANONICAL_BOOTSTRAP')
        need(type(launch_custody) is OriginalLaunchCustody and type(launch_claim) is tuple and len(launch_claim)==3,'ORIGINAL_LAUNCH_CUSTODY_REQUIRED')
        self._launch_custody=launch_custody
        self._launch_claim=launch_claim
        need(callable(require_execution) and launch_claim==(execution_anchor.operation,execution_anchor.reservation,
             execution_anchor.guardian[0]),'ORIGINAL_JOB_SCOPE')
        self._execution_anchor=execution_anchor
        self._require_job_execution=require_execution
        self._job_process=OriginalJobProcess(job_handle,require_execution)
        self.bootstrap=bootstrap;self._bootstrap_check=bootstrap.assert_intact;self._actor=threading.current_thread();self.attempted=False;self.failed=False;self.first_error=None
        self.scope=None;self.plan_guard=None;self.plan_row=None;self.source_view=None;self.current_self=None;self.own_reader=None;self.admission=None;self.budget=None;self.ui=None;self.providers=None;self.session=None;self.bundle=None;self.external_rows=None
        self._bootstrap_check();self.reader=reader_module();attested=bootstrap.attest_sources()
        rows=[dict(name='runtime:'+name,**row) for name,row in attested.items()]
        # Include the unchanged bootstrap's data/runtime snapshots as well as its
        # compiled module buffers. Deduplicate exact paths without losing pins.
        indexed={r['path'].casefold():r for r in rows}
        for i,(path,raw,identity,limit) in enumerate(bootstrap.snapshots):
            row=dict(name='bootstrap-snapshot:'+str(i),**raw_pin(path,raw));key=row['path'].casefold()
            if key in indexed:need(all(indexed[key][k]==row[k] for k in ('sha256','byteLength')),'DUPLICATE_BOOTSTRAP_PIN')
            else:rows.append(row);indexed[key]=row
        rows.extend({k:r[k] for k in ('name','path','sha256','byteLength')} for r in pins.PRIMITIVE_ROWS)
        rows.extend(copy.deepcopy(pins.ADDITIONAL_SOURCE_ROWS))
        need(hasattr(pins,'EXTRA_W_SOURCE_ROWS') and hasattr(pins,'EXTERNAL_CODE_ROWS'),'COMPLETE_REVIEWED_CONTROL_SOURCE_PINS_REQUIRED')
        rows.extend(copy.deepcopy(pins.EXTRA_W_SOURCE_ROWS));self.rows=rows
        self.guard=sg.SourceGuard(self.reader,rows);self.primitives=primitive_binding.make_primitives(self.guard,pins.PRIMITIVE_ROWS);self.evidence=evidence_binding.make_evidence_tools(self.guard,self.primitives)
        self._execution_budget=attach_to_parent(
            self._execution_anchor,self.primitives.exports['LiveScopedNativeBudget'])
    def check_sources(self):
        need(not self.failed and threading.current_thread() is self._actor and self.bootstrap.assert_intact==self._bootstrap_check,'ORIGINAL_FACTORY_CONTEXT')
        self._bootstrap_check();need(self.guard.assert_current() is True,'CURRENT_FACTORY_SOURCE_GUARD')
        if self.plan_guard is not None:need(self.plan_guard.assert_current() is True,'CURRENT_ORIGINAL_PLAN')
        return True
    def fail(self,error):
        if not self.failed:self.first_error=error
        self.failed=True
    def create_once(self,scope):
        try:
            self.check_sources();need(not self.attempted,'FACTORY_CONSUMED');self.attempted=True
            archive_binding=probe_storage_contract.bind_archive(self.guard.raw('storage:contract'))
            probe_receipt.binding(scope);self.scope=copy.deepcopy(scope)
            need(scope['implementationSha256']==self.bootstrap.attest_bootstrap()['sourcesManifestSha256'],'EXACT_IMPLEMENTATION_SOURCE_MANIFEST')
            plan=Path(self.bootstrap.loader.root)/'OPERATION-PLAN.txt';raw=self.reader.secure_read(plan,max_bytes=65536)
            need(hashlib.sha256(raw).hexdigest()==scope['planSha256'],'EXACT_OPERATION_PLAN')
            self.plan_row=dict(name='operation-plan',**raw_pin(plan,raw));self.plan_guard=sg.SourceGuard(self.reader,[self.plan_row])
            factory=self
            class CompleteSourceView:
                def assert_current(view):return factory.check_sources()
                def raw(view,name):return factory.plan_guard.raw(name) if name=='operation-plan' else factory.guard.raw(name)
                def row(view,name):return factory.plan_guard.row(name) if name=='operation-plan' else factory.guard.row(name)
            self.source_view=CompleteSourceView()
            # Real root sends prepare only after its unchanged R4 adapter has
            # bound this exact parent. First read active only; refuse a foreign
            # operation before deriving/reading any reservation-specific slot.
            active_raw=self.evidence.read_common(COMMON/'state/active.json',COMMON/'state',limit=4096)
            active=probe_own_admission.parse(active_raw)
            need(active.get('protocol')=='DSG_PI_SERIAL_V1' and active.get('milestone')=='BKL-051' and active.get('operation')==scope['operationRef'] and probe_own_admission.reservation(active.get('reservation')),'EXPECTED_OWN_ORDINARY_ADMISSION')
            need((active['operation'],active['reservation'],active.get('coordinatorPid'))==self._launch_claim,'OWN_ADMISSION_HANDOFF_CHANGED')
            self._launch_custody.require_live()
            res=active['reservation'];self.current_self=probe_own_admission.CurrentSelfFacts();self.own_reader=probe_own_admission.FixedOwnBindingReader(res,self.evidence)
            self.admission=probe_own_admission.OwnAdmission(scope,res,current_self=self.current_self,reader=self.own_reader,verify_sources=self.check_sources)
            self.admission.verify('FACTORY_BEFORE_ANY_OPERATION_ROOT',scope)
            need(self.admission._preimages['active.json']['raw']==active_raw,'OWN_ACTIVE_CHANGED_DURING_FACTORY')
            seconds=read_reviewed_seconds(raw,expected_sha256=scope['planSha256'],expected_bytes=len(raw))
            need(type(self._execution_budget) is self.primitives.exports['LiveScopedNativeBudget'] and
                 seconds==self._execution_anchor.seconds and self._execution_anchor.operation==scope['operationRef'],
                 'JOB_BUDGET_FROM_ORIGINAL_PLAN')
            self._require_job_execution()
            self.budget=self._execution_budget
            sources=[dict(role=r['role'],raw=self.guard.raw('native:'+r['role']),sha256=r['sha256']) for r in pins.NATIVE_SOURCES]
            need(pins.PI_IMAGE_PIN['path']==EXE and pins.PI_IMAGE_PIN['sha256']=='76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943','FIXED_REVIEWED_NATIVE_IMAGE')
            root=W/'native-api-probe-operations'/scope['operationRef'];need(root.parent.is_dir(),'PREPARED_OPERATION_CONTAINER_REQUIRED')
            self.ui=probe_ui_bindings.ProbeUiBindings(scope,res,pins.PI_IMAGE_PIN['sha256'],contract=probe_ui_contract,exit_facts_class=probe_original_exit.OriginalExitFacts,held_type=self.primitives.exports['HeldNativeProcess'],now=now,window_query=current_owned_window,read_evidence=lambda name:self.evidence.read_regular(root/name,root))
            self.ui_capture=probe_ui_capture.LatestOwnedUiCapture(root,scope,read_evidence=lambda name:self.evidence.read_regular(root/name,root,limit=65536),directory_names_once=self.primitives.exports['directory_names_once'])
            external=copy.deepcopy(pins.EXTERNAL_CODE_ROWS);allowed={'coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md'}
            need(type(external) is list and len(external)==5 and {Path(r['path']).name for r in external}==allowed and all(Path(r['path']).parent==COMMON and set(r)=={'path','sha256','byteLength'} for r in external),'FIXED_COMMON_SOURCE_ROWS')
            self.external_rows=external;factory=self
            class CompleteRuntimeSourceStore(PermitEvidenceStore):
                def __init__(owner,*args):super().__init__(*args,runtime_python_reader=factory.reader.secure_read)
            class ProvidersWithExternalLocks(probe_providers.ProbeProviders):
                def prepare_once(owner,binding,budget):
                    value=super().prepare_once(binding,budget);extra=[]
                    for i,row in enumerate(factory.external_rows):
                        raw=factory.evidence.read_common(row['path'],COMMON,limit=1048576,source_pin=row);need(raw_pin(row['path'],raw)==row,'CURRENT_COMMON_SOURCE')
                        owner.store.create_once('external-source-'+str(i).zfill(4)+'.bin',raw);extra.append(copy.deepcopy(row))
                    for name,row in factory.admission._preimages.items():
                        raw=row['raw'];owner.store.create_once('own-binding-'+name,raw);extra.append(raw_pin(COMMON/'state'/name,raw))
                    owner.store.create_once('external-source-index.json',probe_evidence.encoded(extra));value['lockRows'].extend(extra)
                    need(len({r['path'].casefold() for r in value['lockRows']})==len(value['lockRows']),'NO_CONTROL_LOCK_ALIAS')
                    owner.preparation=copy.deepcopy(value);return value
            def publish_bound(operation, token, verify):
                store = self.providers.store
                store._guard()
                need(operation == store.root, 'PERMIT_ORIGINAL_ROOT')
                identity = publish_effects(operation, token, verify, store.permit_root_identity)
                store.adopt_permit(identity, token)
            self.effects_permit=probe_entry.EffectsPermit(probe_entry.render_entry,root,scope,publish_bound)
            self.providers=ProvidersWithExternalLocks(scope,budget=self.budget,source_guard=self.source_view,source_rows=self.rows+[self.plan_row],primitives=self.primitives,evidence_tools=self.evidence,store_class=CompleteRuntimeSourceStore,entry_builder=self.effects_permit.render,receipt_validator=probe_observation.validate_observation,sources=sources,root=root,executable_pin=pins.PI_IMAGE_PIN,callbacks=dict(verify_admission=self.admission.verify,verify_terminal=self.ui.verify_terminal,resolve_ui_review=self.ui_capture.resolve,describe_owned_context=self.ui.describe_owned_context,review_ui=self.ui.review_ui,close_ui=self.ui.close_ui),archive_binding=archive_binding,reservation=self.admission.res)
            spawn,grant_after_original_capture=job_start_callbacks(self,native_job_argv)
            self.session=probe_session.ApiProbeSession(scope,budget=self.budget,providers={name:getattr(self.providers,name) for name in probe_session.PROVIDER_NAMES},components=dict(spawn_native=spawn,verify_after_capture=grant_after_original_capture,HeldNativeProcess=self.primitives.exports['HeldNativeProcess'],NativeReadLocks=self.primitives.exports['NativeReadLocks']))
            self.bundle=dict(session=self.session,providers=self.providers);return self.bundle
        except BaseException as error:self.fail(error);raise

KERNEL = c.WinDLL("kernel32", use_last_error=True)


def api(name, restype, *args):
    function = getattr(KERNEL, name)
    function.argtypes, function.restype = args, restype
    return function


write_file = api("WriteFile", w.BOOL, w.HANDLE, w.LPCVOID, w.DWORD, c.POINTER(w.DWORD), w.LPVOID)
flush_file = api("FlushFileBuffers", w.BOOL, w.HANDLE)
invalid = c.c_void_p(-1).value


class RenameHeader(c.Structure):
    _fields_ = [("replace", w.DWORD), ("directory", w.HANDLE), ("byte_length", w.DWORD), ("filename", w.WCHAR)]


def rename_without_replace(files, file, target):
    encoded = str(target).encode("utf-16-le")
    offset = RenameHeader.filename.offset
    buffer = c.create_string_buffer(max(c.sizeof(RenameHeader), offset + len(encoded) + 2))
    header = RenameHeader.from_buffer(buffer)
    header.replace = 0
    header.directory = None
    header.byte_length = len(encoded)
    c.memmove(c.addressof(buffer)+offset, encoded, len(encoded))
    if not files.set_info(file, 3, buffer, len(buffer)):
        raise c.WinError(c.get_last_error())


class PermitEvidenceStore(probe_evidence.ProbeEvidenceStore):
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


def publish_effects(operation, value, verify, prepared_identity):
    operation = Path(operation)
    if not (operation.is_absolute() and operation.resolve(strict=True) == operation and
            operation.is_dir() and type(value) is bytes and len(value) == 32):
        raise ValueError("PERMIT_SCOPE")
    files = WindowsFiles()
    target = operation / probe_entry.FINAL
    with permit_directory(files, operation.parent), permit_directory(files, operation) as directory:
        need(files.identity(directory) == prepared_identity, "PERMIT_PREPARED_DIRECTORY")
        if verify() is not True:
            raise ValueError("PERMIT_BEFORE_STAGE")
        stage = operation / (".effects-permit-" + secrets.token_hex(16) + ".pending")
        handle = files.open_file(str(stage), 0xC0010000, 0, None, 1, 0x00200080, None)
        if handle == invalid:
            raise c.WinError(c.get_last_error())
        renamed = False
        primary = None
        try:
            file_identity = files.identity(handle)
            actual = w.DWORD()
            payload = c.create_string_buffer(value)
            if not write_file(handle, payload, len(value), c.byref(actual), None):
                raise c.WinError(c.get_last_error())
            if actual.value != len(value):
                raise ValueError("PERMIT_SHORT_WRITE")
            if not flush_file(handle):
                raise c.WinError(c.get_last_error())
            if files.identity(directory) != prepared_identity or verify() is not True:
                raise ValueError("PERMIT_BEFORE_RENAME")
            rename_without_replace(files, handle, target)
            renamed = True
            return file_identity
        except BaseException as error:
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
                raise error


if __name__=='__main__':raise RuntimeError('UNCHANGED_R6_BOOTSTRAP_AND_REAL_ROOT_ADMISSION_REQUIRED')
