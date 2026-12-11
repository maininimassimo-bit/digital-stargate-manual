"""Concrete IO/retention providers for the existing ApiProbeSession.

Definitions only. Authentic admission and actual CUA evidence validators are
mandatory original caller callbacks, never inferred from a JSON field. A future
production bootstrap must bind all definitions and the fixed PixInsight image;
this file alone has no production launch or fixture CLI.
"""
import copy,datetime,hashlib,json,re,subprocess,threading
from contextlib import ExitStack
from pathlib import Path
from .launch_custody import OriginalJobProcess
from .release_custody import ArchivePublication, BasicInfo, StandardInfo, WindowsFiles
from .probe_storage_custody import ArchiveDirectoryBinding, WinDirectories, pin_directories

W=Path('O:/dsg-shared-runtime-v3');A=Path('O:/dsg-shared-r4-permanent-v3')
CALLBACKS={'verify_admission','verify_terminal','resolve_ui_review','describe_owned_context','review_ui','close_ui'}
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_PROVIDERS_'+why)
def json_bytes(value):
    import json
    return (json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))+'\n').encode()
def pin(path,raw):return dict(path=Path(path).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),byteLength=len(raw))

class ProbeProviders:
    def __init__(self,scope,*,budget,source_guard,source_rows,primitives,evidence_tools,store_class,
                 entry_builder,receipt_validator,sources,root,executable_pin,callbacks,archive_binding,reservation):
        need(type(callbacks) is dict and set(callbacks)==CALLBACKS and all(callable(v) for v in callbacks.values()),'EXACT_ORIGINAL_CALLBACKS')
        self.scope=copy.deepcopy(scope);self._scope=copy.deepcopy(scope);self.budget=budget;self.source_guard=source_guard;self.primitives=primitives;self.evidence=evidence_tools
        self.callbacks=dict(callbacks);self._callbacks=dict(callbacks);self._actor=threading.current_thread()
        self._guard_source=source_guard.assert_current;self._guard_primitives=primitives.assert_current;self._guard_evidence=evidence_tools.assert_current
        self._budget_running=budget.require_running;self._budget_check=budget.check
        self._budget_fields=('_origin','_deadline','_origin_wall','_wall_deadline','_seconds','_clock','_wall_clock')
        self._original_budget=tuple(getattr(budget,k) for k in self._budget_fields)
        self.source_rows=copy.deepcopy(source_rows);self._source_rows=copy.deepcopy(source_rows)
        self.sources=copy.deepcopy(sources);self._sources=copy.deepcopy(sources)
        self.root=Path(root);self._root=self.root;self.executable_pin=copy.deepcopy(executable_pin);self._executable_pin=copy.deepcopy(executable_pin)
        self._store_class=store_class;self._build_entry=entry_builder;self._validate_receipt=receipt_validator
        self.store=None;self.preparation=None;self.prepare_attempted=False;self.terminal_raw=None;self.receipt_raw=None;self.receipt_pin=None
        self.process=None;self.held=None;self.original_identity=None;self.classification=None;self.retained=None;self.ui_review_raw=None;self.ui_review=None;self.ui_close_raw=None
        self.additional_observation_records=[];self.event_index=0;self.failure_set=False;self.first_error=None;self.secondary_errors=[];self.permanent_root=None;self.permanent_records=None;self.permanent_binding=None;self.final_result=None
        self.archive_binding=archive_binding;self._archive_binding=archive_binding
        need(type(archive_binding) is ArchiveDirectoryBinding and archive_binding.root==A,'QUALIFIED_PERMANENT_ARCHIVE_BINDING')
        need(type(reservation) is str and re.fullmatch(
            r'[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}',reservation) is not None,
            'ORIGINAL_ARCHIVE_RESERVATION')
        self._archive_reservation=reservation
        self._archive_release_proof=None
        self.verify_scope('CONSTRUCTED',self.scope)
    def _fail(self,error):
        if not self.failure_set:self.first_error=error;self.failure_set=True
        else:self.secondary_errors.append(error)
    def verify_scope(self,stage,scope):
        try:
            need(not self.failure_set and threading.current_thread() is self._actor,'ACTOR_OR_STICKY_FAILURE')
            need(scope==self._scope==self.scope and self.root==self._root and self.executable_pin==self._executable_pin and self.source_rows==self._source_rows and self.sources==self._sources,'ORIGINAL_DESCRIPTOR_CHANGED')
            need(self.archive_binding is self._archive_binding and self.archive_binding.assert_current() is True,'ORIGINAL_ARCHIVE_BINDING')
            need(set(self.callbacks)==set(self._callbacks) and all(self.callbacks[k] is v for k,v in self._callbacks.items()),'ORIGINAL_CALLBACK_CHANGED')
            need(self.source_guard.assert_current==self._guard_source and self.primitives.assert_current==self._guard_primitives and self.evidence.assert_current==self._guard_evidence,'ORIGINAL_GUARD_METHODS')
            need(self.budget.require_running==self._budget_running and self.budget.check==self._budget_check and tuple(getattr(self.budget,k) for k in self._budget_fields)==self._original_budget,'ORIGINAL_BUDGET_CHANGED')
            need(self._guard_source() is True and self._guard_primitives() is True and self._guard_evidence() is True,'SOURCE_BINDING_CURRENT')
            need(self._callbacks['verify_admission'](stage,copy.deepcopy(scope)) is None,'ADMISSION_VERIFY_OR_THROW')
            for row in self._source_rows:
                actual=self.source_guard.row(row['name']);need(all(actual[k]==row[k] for k in ('sha256','byteLength')) and Path(actual['path'])==Path(row['path']),'SOURCE_ROW_CHANGED')
        except BaseException as error:self._fail(error);raise
    def prepare_once(self,scope,budget):
        try:
            self.verify_scope('PROVIDER_PREPARE',scope);need(budget is self.budget and not self.prepare_attempted,'ORIGINAL_BUDGET_OR_PREPARE_CONSUMED');self.prepare_attempted=True
            self.store=self._store_class(self.primitives,self.evidence,lambda:self.verify_scope('STORE',self._scope))
            self.store.claim_once(self.root.as_posix(),scope)
            deadline=self.budget._wall_deadline
            need(type(deadline) is datetime.datetime and deadline.tzinfo is datetime.timezone.utc and deadline.microsecond==0,'ORIGINAL_UTC_DEADLINE')
            epoch=datetime.datetime(1970,1,1,tzinfo=datetime.timezone.utc);delta=deadline-epoch
            milliseconds=(delta.days*86400+delta.seconds)*1000
            raw=self._build_entry(self.sources,scope,self.root.as_posix(),deadline_epoch_milliseconds=milliseconds,maximum_seconds=self.budget._seconds)
            entry=self.store.create_once('entry.js',raw)
            for index,row in enumerate(self._source_rows):
                self.store.create_once('source-'+str(index).zfill(4)+'.bin',self.source_guard.raw(row['name']))
            self.store.create_once('source-index.json',json_bytes(self._source_rows))
            lock_rows=[copy.deepcopy(self._executable_pin),{k:entry[k] for k in ('path','sha256','byteLength')}]
            lock_rows.extend({k:row[k] for k in ('path','sha256','byteLength')} for row in self._source_rows)
            need(len({row['path'].casefold() for row in lock_rows})==len(lock_rows),'LOCK_PATH_ALIAS')
            self.preparation=dict(executable=self._executable_pin['path'],entry=entry['path'],work=self.root.as_posix(),lockRows=lock_rows,entryPin={k:entry[k] for k in ('path','sha256','byteLength')},sourceProof=dict(sourceRows=copy.deepcopy(self._source_rows),nativeAdmissionGranted=False))
            return copy.deepcopy(self.preparation)
        except BaseException as error:self._fail(error);raise
    def write_event(self,name,value):
        try:
            self.verify_scope('EVENT',self._scope);self.event_index+=1;need(self.event_index<=999999,'EVENT_BOUND')
            return self.store.create_once('event-'+str(self.event_index).zfill(6)+'.json',json_bytes(dict(event=name,value=value,scientificAcceptance=False)))
        except BaseException as error:self._fail(error);raise
    def _original(self,process,held):
        need(type(process) is OriginalJobProcess and type(held) is self.primitives.exports['HeldNativeProcess'] and held._process is process,'ORIGINAL_JOB_AND_HELD_TYPE')
        if self.process is None:
            self.process=process;self.held=held;self.original_identity=copy.deepcopy(held.identity())
        need(process is self.process and held is self.held and held.identity()==self.original_identity,'ORIGINAL_PROCESS_OR_IDENTITY_CHANGED')
    def observe_original(self,process,held):
        try:
            if self.process is None:self._original(process,held)
            need(type(process) is OriginalJobProcess and type(held) is self.primitives.exports['HeldNativeProcess'] and process is self.process and held is self.held,'ORIGINAL_OBSERVER_OBJECTS')
            # HeldNativeProcess.observe deliberately polls its captured original
            # handle even after an identity failure. Never adopt a replacement
            # by re-running _original/identity, which would deny that observation.
            raw=held.observe()
            if raw['identityTrusted'] is not True:self._fail(ValueError('API_PROBE_PROVIDERS_ORIGINAL_IDENTITY_UNCERTAIN'))
            return dict(state='ORIGINAL_HANDLE_RUNNING' if raw['processObservation']=='HELD_RUNNING' else 'ORIGINAL_HANDLE_EXIT_OBSERVED',exitCode=raw['exitCode'],identityTrusted=raw['identityTrusted'],identity=copy.deepcopy(self.original_identity))
        except BaseException as error:self._fail(error);raise
    def owned_ui_context(self,prepared,process,held):
        try:
            self.verify_scope('OWNED_UI_CONTEXT',self._scope);self._original(process,held);need(prepared==self.preparation,'ORIGINAL_CONTEXT_PREPARATION')
            need(self.observe_original(process,held)['state']=='ORIGINAL_HANDLE_RUNNING','ORIGINAL_CONTEXT_PROCESS_NOT_LIVE')
            return self._callbacks['describe_owned_context'](self._scope,self.preparation,process,held)
        except BaseException as error:self._fail(error);raise
    def supply_terminal_observation(self,raw,process,held):
        try:
            self.verify_scope('TERMINAL_OBSERVATION',self._scope);self._original(process,held)
            need(self.terminal_raw is None and type(raw) is bytes and 0<len(raw)<=65536,'ONE_BOUNDED_TERMINAL_OBSERVATION')
            need(self._callbacks['verify_terminal'](raw,self._scope,self.preparation,process,held) is None,'ACTUAL_TERMINAL_VERIFY_OR_THROW')
            self.store.create_once('terminal-observation.bin',raw);self.terminal_raw=raw
        except BaseException as error:self._fail(error);raise
    def read_probe(self,preparation,process,held):
        try:
            self.verify_scope('READ_PROBE',self._scope);self._original(process,held);need(preparation==self.preparation,'PREPARATION_CHANGED')
            need(self.observe_original(process,held)['state']=='ORIGINAL_HANDLE_RUNNING','EXIT_BEFORE_TERMINAL_CAPTURE')
            if self.terminal_raw is None:return None
            need(self._callbacks['verify_terminal'](self.terminal_raw,self._scope,self.preparation,process,held) is None,'ACTUAL_TERMINAL_VERIFY_OR_THROW')
            terminal=json.loads(self.terminal_raw)
            is_diagnostic=terminal.get('protocol')=='DSG_CAL_API_OWNED_DIAGNOSTIC_UI_V1'
            p=self.root/('native-diagnostic.json' if is_diagnostic else 'probe-receipt.json');raw=self.evidence.read_regular(p,self.root,limit=65536)
            # The callback already verified the actual exception line, original
            # idle/empty window and fixed native-receipt observation. Preserve
            # all root console/tool/frame/window bytes before any close.
            for name,row in sorted(terminal['evidence'].items()):
                source=self.root/row['path'];data=self.evidence.read_regular(source,self.root,limit=16777216)
                need(hashlib.sha256(data).hexdigest()==row['sha256'],'TERMINAL_EVIDENCE_CHANGED')
                self.store.create_once('terminal-evidence-'+name.lower()+'.bin',data)
                candidate=pin(source,data)
                if all(r['path']!=candidate['path'] for r in self.additional_observation_records):self.additional_observation_records.append(candidate)
                else:need(candidate in self.additional_observation_records,'TERMINAL_EVIDENCE_ALIAS_CHANGED')
            if is_diagnostic and terminal['nativeReceiptObservation']['state']=='CAPTURED':
                source=self.root/'probe-receipt.json';data=self.evidence.read_regular(source,self.root,limit=65536)
                need(pin(source,data)['sha256']==terminal['nativeReceiptObservation']['sha256'] and len(data)==terminal['nativeReceiptObservation']['byteLength'],'DIAGNOSTIC_NATIVE_RECEIPT_CHANGED')
                self.store.create_once('captured-native-receipt.bin',data);self.additional_observation_records.append(pin(source,data))
            self.store.create_once('captured-native-diagnostic.bin' if is_diagnostic else 'captured-receipt.bin',raw);self.receipt_raw=raw;self.receipt_pin=pin(p,raw);return raw
        except BaseException as error:self._fail(error);raise
    def validate_probe(self,raw,scope):
        try:
            self.verify_scope('VALIDATE_PROBE',scope);need(raw is self.receipt_raw,'ORIGINAL_CAPTURED_BYTES')
            result=self._validate_receipt(raw,scope);self.classification=copy.deepcopy(result);return result
        except BaseException as error:self._fail(error);raise
    def retain_before_close(self,preparation,observation,classification,process,held):
        try:
            self.verify_scope('RETAIN',self._scope);self._original(process,held)
            need(preparation==self.preparation and observation is self.receipt_raw and classification==self.classification,'ORIGINAL_TERMINAL_CLASSIFICATION')
            records=[{k:r[k] for k in ('path','sha256','byteLength')} for r in self.store.records.values()]
            records.append(copy.deepcopy(self.receipt_pin));records.extend(copy.deepcopy(self.additional_observation_records));records.extend({k:r[k] for k in ('path','sha256','byteLength')} for r in self._source_rows)
            self.retained=self.store.retain_once(records);return copy.deepcopy(self.retained)
        except BaseException as error:self._fail(error);raise
    def verify_retained(self,retained):self.store.verify_retained(retained)
    def validate_ui_review(self,raw,scope,classification,process,held,retained):
        try:
            self.verify_scope('UI_REVIEW',scope);self._original(process,held);self.store.verify_retained(retained)
            need(classification==self.classification and callable(raw),'ORIGINAL_PENDING_CONFIRMATION')
            def check_original_deadline():
                need(self.budget.require_running==self._budget_running and self.budget.check==self._budget_check and
                     tuple(getattr(self.budget,k) for k in self._budget_fields)==self._original_budget,
                     'ORIGINAL_BUDGET_CHANGED')
                self._budget_running()
            confirmed=raw(check_original_deadline)
            raw=self._callbacks['resolve_ui_review'](confirmed,scope,self.preparation,classification,process,held,retained)
            need(type(raw) is bytes and 0<len(raw)<=65536,'RESOLVED_UI_REVIEW_BYTES')
            value=self._callbacks['review_ui'](raw,scope,self.preparation,classification,process,held,retained)
            need(type(value) is dict,'UI_REVIEW_RESULT_REQUIRED');self.store.create_once('ui-review.bin',raw);self.ui_review_raw=raw;self.ui_review=copy.deepcopy(value);return copy.deepcopy(value)
        except BaseException as error:self._fail(error);raise
    def validate_ui_close(self,raw,ui_review,observed,scope,process,held):
        try:
            self.verify_scope('UI_CLOSE',scope);self._original(process,held)
            need(ui_review==self.ui_review and type(raw) is bytes and 0<len(raw)<=65536,'UI_REVIEW_OR_BYTE_BOUND')
            value=self._callbacks['close_ui'](raw,self.ui_review_raw,ui_review,observed,scope,process,held)
            need(type(value) is dict,'UI_CLOSE_RESULT_REQUIRED');self.store.create_once('ui-close.bin',raw);self.ui_close_raw=raw;return copy.deepcopy(value)
        except BaseException as error:self._fail(error);raise
    def _exit_zero(self):
        self.process.require_normal_exit_eligible()
        observed=self.observe_original(self.process,self.held)
        need(observed['state']=='ORIGINAL_HANDLE_EXIT_OBSERVED' and type(observed['exitCode']) is int and observed['exitCode']==0,'ORIGINAL_ZERO_EXIT_REQUIRED')
    def finalize_after_exit(self,preparation,retained,classification,ui_review,ui_close,observed):
        try:
            self.verify_scope('FINALIZE',self._scope);self._exit_zero();need(preparation==self.preparation and classification==self.classification and ui_review==self.ui_review,'ORIGINAL_FINALIZATION_CONTEXT')
            with ExitStack() as custody:
                custody.enter_context(pin_directories(WinDirectories(),self.archive_binding))
                self.archive_binding.assert_current()
                target_directory=self.archive_binding.root/('api-probe-'+self._scope['operationRef'])
                try:target_directory.lstat()
                except FileNotFoundError:pass
                else:raise FileExistsError('ARCHIVE_OPERATION_ALREADY_EXISTS')
                sources={'source-'+str(i).zfill(4)+'.bin':self.source_guard.raw(r['name']) for i,r in enumerate(self._source_rows)}
                proof=self.store.snapshot_after_exit_once(retained,sources,{},verify_original_exit=self._exit_zero)
                archive=Path(proof['capsule'])/'operation-prefinal.zip'
                raw=self.evidence.read_regular(archive,archive.parent,limit=268435456)
                archive_pin=pin(archive,raw)
                need(archive_pin['sha256']==proof['zipSha256'] and archive_pin['byteLength']==proof['zipBytes'],
                     'PREFINAL_ARCHIVE_CHANGED')
                target=target_directory/'operation-prefinal.zip'
                record=dict(protocol='DSG_CAL_API_PROBE_FINAL_ACCOUNTING_V1',binding=self._scope,
                            classification=classification,originalExit=observed,preFinalArchive=proof,
                            permanentArchive=pin(target,raw),scientificAcceptance=False,qualifiedControls=0,
                            sharedReleasePerformed=False)
                accounting_raw=json_bytes(record)
                self.store.create_once('postexit-accounting.json',accounting_raw)
                def guard(phase):
                    self.verify_scope('ARCHIVE_PUBLICATION_'+phase,self._scope)
                    self._exit_zero()
                volume, file_id, _ = self.archive_binding.ancestry[-1][1]
                publisher=ArchivePublication(files=WindowsFiles(),root=self.archive_binding.root,
                    root_identity=(volume,file_id.to_bytes(16,'little')),operation=self._scope['operationRef'],
                    reservation=self._archive_reservation,
                    guard=guard)
                published=publisher.publish(raw,accounting_raw)
                operation_binding=ArchiveDirectoryBinding.capture(target_directory,self.archive_binding.device)
                volume,file_id,_=operation_binding.ancestry[-1][1]
                need((volume,file_id.to_bytes(16,'little'))==publisher.published_identity,'PUBLISHED_ARCHIVE_REPLACED')
                custody.enter_context(pin_directories(WinDirectories(),operation_binding))
                self.permanent_root=target_directory
                self.permanent_binding=operation_binding
                self.permanent_records=list(published.values())
                self._permanent_member_ids=dict(publisher.published_members)
                self._verify_permanent_records()
            self.final_result=copy.deepcopy(record);return copy.deepcopy(record)
        except BaseException as error:self._fail(error);raise
    def _verify_permanent_records(self):
        names={Path(row['path']).name for row in self.permanent_records}
        need({leaf.name for leaf in self.permanent_root.iterdir()}==names,'PERMANENT_ARCHIVE_MEMBER_SET')
        for row in self.permanent_records:
            raw=self.evidence.read_regular(row['path'],self.permanent_root,limit=row['byteLength'])
            need(pin(row['path'],raw)==row,'PERMANENT_ARCHIVE_CHANGED')

    def _capture_archive_release_proof(self):
        files=WindowsFiles()
        folder=self.permanent_root
        def identifier(handle):
            volume,file_id=files.identity(handle)
            return [str(volume),file_id.hex()]

        with pin_directories(WinDirectories(),self.permanent_binding), ExitStack() as holds:
            directory=identifier(holds.enter_context(files.directory(folder)))
            records={}
            for row in self.permanent_records:
                leaf=Path(row['path']).name
                handle,stream=holds.enter_context(files.reader(folder/leaf))
                need(files.identity(handle)==self._permanent_member_ids[leaf],'PERMANENT_ARCHIVE_MEMBER_IDENTITY')
                basic=files.info(handle,0,BasicInfo)
                standard=files.info(handle,1,StandardInfo)
                need(not basic.attributes & 0x410 and not standard.directory and not standard.delete_pending
                     and standard.links==1 and standard.size==row['byteLength'],'PERMANENT_ARCHIVE_MEMBER_METADATA')
                digest=hashlib.sha256()
                remaining=row['byteLength']
                while remaining:
                    block=stream.read(min(remaining,1048576))
                    need(block,'PERMANENT_ARCHIVE_SHORT_READ')
                    digest.update(block)
                    remaining-=len(block)
                need(not stream.read(1) and digest.hexdigest()==row['sha256'],'PERMANENT_ARCHIVE_CHANGED')
                records[leaf]=dict(identity=identifier(handle),byteLength=row['byteLength'],sha256=row['sha256'])
            need({entry.name for entry in folder.iterdir()}==set(records),'PERMANENT_ARCHIVE_MEMBER_SET')
            return dict(operation=self._scope['operationRef'],reservation=self._archive_reservation,
                        directory=directory,records=records)

    def archive_release_proof(self):
        self.verify_scope('ARCHIVE_RELEASE_PROOF',self._scope)
        need(self._archive_release_proof is not None,'ARCHIVE_RELEASE_PROOF_UNAVAILABLE')
        return copy.deepcopy(self._archive_release_proof)

    def release_files(self,retained,final_result):
        try:
            self.verify_scope('RELEASE_FILES',self._scope);self._exit_zero();self.store.verify_retained(retained)
            need(final_result==self.final_result and self.permanent_records is not None,'ORIGINAL_FINAL_ACCOUNTING')
            need(self._archive_release_proof is None,'ARCHIVE_RELEASE_PROOF_CONSUMED')
            self._archive_release_proof=self._capture_archive_release_proof()
            # IO above already completed its one explicit known close. Source
            # handles remain owned by ApiProbeSession until its next release step.
        except BaseException as error:self._fail(error);raise

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_SOURCE_BOUND_PRODUCTION_BOOTSTRAP_REQUIRED')
