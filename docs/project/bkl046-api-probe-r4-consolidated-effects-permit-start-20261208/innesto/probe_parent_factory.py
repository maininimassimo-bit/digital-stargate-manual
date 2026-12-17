"""Production factory candidate for the unchanged verified R6 bootstrap.

No automatic entry. The original root must own actual ordinary admission before
prepare. This module has no fixture switch, lease writer, process adoption or UI
automation. Real CUA evidence is consumed only through the owned UI contracts.
"""
import copy,datetime,hashlib,json,subprocess,sys,threading
from pathlib import Path
from tools.scientific_transients import native_verified_bootstrap as canonical
from tools.scientific_transients.launch_custody import OriginalLaunchCustody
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

class VerifiedProbeFactory:
    """Retain every partial original component before the next operation."""
    def __init__(self,bootstrap,*,launch_custody,launch_claim):
        need(type(bootstrap) is canonical.BootstrapSession,'EXACT_CANONICAL_BOOTSTRAP')
        need(type(launch_custody) is OriginalLaunchCustody and type(launch_claim) is tuple and len(launch_claim)==3,'ORIGINAL_LAUNCH_CUSTODY_REQUIRED')
        self._launch_custody=launch_custody
        self._launch_claim=launch_claim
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
            self.budget=self.primitives.exports['LiveScopedNativeBudget'](3600)
            sources=[dict(role=r['role'],raw=self.guard.raw('native:'+r['role']),sha256=r['sha256']) for r in pins.NATIVE_SOURCES]
            need(pins.PI_IMAGE_PIN['path']==EXE and pins.PI_IMAGE_PIN['sha256']=='76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943','FIXED_REVIEWED_NATIVE_IMAGE')
            root=W/'native-api-probe-operations'/scope['operationRef'];need(root.parent.is_dir(),'PREPARED_OPERATION_CONTAINER_REQUIRED')
            self.ui=probe_ui_bindings.ProbeUiBindings(scope,res,pins.PI_IMAGE_PIN['sha256'],contract=probe_ui_contract,exit_facts_class=probe_original_exit.OriginalExitFacts,held_type=self.primitives.exports['HeldNativeProcess'],now=now,window_query=current_owned_window,read_evidence=lambda name:self.evidence.read_regular(root/name,root))
            self.ui_capture=probe_ui_capture.LatestOwnedUiCapture(root,scope,read_evidence=lambda name:self.evidence.read_regular(root/name,root,limit=65536),directory_names_once=self.primitives.exports['directory_names_once'])
            external=copy.deepcopy(pins.EXTERNAL_CODE_ROWS);allowed={'coordinator.py','original-parent-adapter.cjs','MANIFEST-R4.json','ARB-R4.md','RQ-R4.md'}
            need(type(external) is list and len(external)==5 and {Path(r['path']).name for r in external}==allowed and all(Path(r['path']).parent==COMMON and set(r)=={'path','sha256','byteLength'} for r in external),'FIXED_COMMON_SOURCE_ROWS')
            self.external_rows=external;factory=self
            class CompleteRuntimeSourceStore(probe_evidence.ProbeEvidenceStore):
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
            self.effects_permit=probe_entry.EffectsPermit(probe_entry.render_entry,root,scope,publish_effects)
            self.providers=ProvidersWithExternalLocks(scope,budget=self.budget,source_guard=self.source_view,source_rows=self.rows+[self.plan_row],primitives=self.primitives,evidence_tools=self.evidence,store_class=CompleteRuntimeSourceStore,entry_builder=self.effects_permit.render,receipt_validator=probe_observation.validate_observation,sources=sources,root=root,executable_pin=pins.PI_IMAGE_PIN,callbacks=dict(verify_admission=self.admission.verify,verify_terminal=self.ui.verify_terminal,resolve_ui_review=self.ui_capture.resolve,describe_owned_context=self.ui.describe_owned_context,review_ui=self.ui.review_ui,close_ui=self.ui.close_ui),archive_binding=archive_binding)
            original_spawn=self.primitives.exports['_spawn_native']
            def spawn(executable,entry,work):
                self.ui.mark_launch_intent_once()
                return self._launch_custody.spawn_original_once(original_spawn,executable,entry,work)
            def grant_after_original_capture(process):
                self.effects_permit.grant(self.session,process,self._launch_custody)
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


def publish_effects(operation, value, verify):
    operation = Path(operation)
    if not (operation.is_absolute() and operation.resolve(strict=True) == operation and
            operation.is_dir() and type(value) is bytes and len(value) == 32):
        raise ValueError("PERMIT_SCOPE")
    files = WindowsFiles()
    target = operation / probe_entry.FINAL
    with files.directory(operation.parent), files.directory(operation) as directory:
        identifier = files.identity(directory)
        if verify() is not True:
            raise ValueError("PERMIT_BEFORE_STAGE")
        stage = operation / (".effects-permit-" + secrets.token_hex(16) + ".pending")
        handle = files.open_file(str(stage), 0xC0010000, 0, None, 1, 0x00200080, None)
        if handle == invalid:
            raise c.WinError(c.get_last_error())
        renamed = False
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
            if files.identity(directory) != identifier or verify() is not True:
                raise ValueError("PERMIT_BEFORE_RENAME")
            rename_without_replace(files, handle, target)
            renamed = True
            return file_identity
        finally:
            try:
                if not renamed:
                    remove = c.c_ubyte(1)
                    if not files.set_info(handle, 4, c.byref(remove), c.sizeof(remove)):
                        raise c.WinError(c.get_last_error())
            finally:
                if not files.close_handle(handle):
                    raise c.WinError(c.get_last_error())


if __name__=='__main__':raise RuntimeError('UNCHANGED_R6_BOOTSTRAP_AND_REAL_ROOT_ADMISSION_REQUIRED')
