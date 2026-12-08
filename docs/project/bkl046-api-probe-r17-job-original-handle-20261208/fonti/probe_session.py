"""Additive no-image API-probe lifecycle. Definitions do not admit a process.

The source-bound parent must supply the original R6 process/lock primitives and
reviewed providers. The original caller gates every command with actual scope;
data bindings never authenticate the human. UI actions remain outside this code.
"""
import copy,threading

def need(ok,why):
    if not ok:raise ValueError(why)

PROVIDER_NAMES=('verify_scope','prepare_once','write_event','read_probe','validate_probe',
                'retain_before_close','verify_retained','validate_ui_review','validate_ui_close',
                'observe_original','owned_ui_context','finalize_after_exit','release_files')
COMPONENT_NAMES=('spawn_native','verify_after_capture','HeldNativeProcess','NativeReadLocks')

def serialized_action(method):
    def invoke(self,*args,**kwargs):
        if self._busy:
            error=RuntimeError('API_PROBE_REENTRANT_ACTION');self._fail(error);raise error
        self._busy=True
        try:return method(self,*args,**kwargs)
        finally:self._busy=False
    return invoke

class ApiProbeSession:
    def __init__(self,scope,*,budget,providers,components):
        need(type(scope) is dict and set(scope)=={'operationRef','sessionNonce','planSha256','implementationSha256'},'API_PROBE_SCOPE')
        import re
        for key,value in scope.items():need(type(value) is str and re.fullmatch('[0-9a-f]{'+str(32 if key in ('operationRef','sessionNonce') else 64)+'}',value) is not None,'API_PROBE_SCOPE_VALUE')
        need(type(providers) is dict and set(providers)==set(PROVIDER_NAMES) and all(callable(v) for v in providers.values()),'EXACT_API_PROBE_PROVIDERS')
        need(type(components) is dict and set(components)==set(COMPONENT_NAMES) and all(callable(v) for v in components.values()),'EXACT_API_PROBE_COMPONENTS')
        need(callable(budget.require_running) and callable(budget.check),'ORIGINAL_API_PROBE_BUDGET')
        self.scope=copy.deepcopy(scope);self._scope=copy.deepcopy(scope);self.budget=budget
        self.providers=providers;self.components=components;self._providers=dict(providers);self._components=dict(components)
        self._budget_running=budget.require_running;self._budget_check=budget.check;self._actor=threading.current_thread()
        self.state='NEW';self.first_error_set=False;self.first_error=None;self.secondary_errors=[]
        self.preparation=None;self.preparation_returned=None;self._preparation=None;self.source_locks=None;self.process=None;self.held=None;self.native_identity=None
        self.probe_observation=None;self.probe_classification=None;self.retention=None;self.ui_review=None;self.ui_close=None
        self.start_attempted=False;self.prepare_attempted=False;self.retention_attempted=False;self.finalization_attempted=False;self.release_attempted=False
        self.events=[];self.final_result=None;self._busy=False
    def _fail(self,error):
        if not self.first_error_set:self.first_error_set=True;self.first_error=error
        elif error is not self.first_error:self.secondary_errors.append(error)
        self.state='HOLD'
    def _custody(self):
        need(threading.current_thread() is self._actor and self.scope==self._scope,'API_PROBE_ACTOR_OR_SCOPE_CHANGED')
        need(self.budget.require_running==self._budget_running and self.budget.check==self._budget_check,'API_PROBE_BUDGET_METHOD_CHANGED')
        need(set(self.providers)==set(self._providers) and all(self.providers[k] is v for k,v in self._providers.items()),'API_PROBE_PROVIDER_CHANGED')
        need(set(self.components)==set(self._components) and all(self.components[k] is v for k,v in self._components.items()),'API_PROBE_COMPONENT_CHANGED')
        if self._preparation is not None:need(self.preparation==self._preparation,'API_PROBE_PREPARATION_CHANGED')
    def _guard(self,stage,*,running=True):
        self._custody();need(not self.first_error_set,'API_PROBE_FAILED_NO_RETRY')
        if running:self._budget_running()
        else:self._budget_check()
        need(self._providers['verify_scope'](stage,copy.deepcopy(self._scope)) is None,'API_PROBE_SCOPE_VERIFY_OR_THROW')
        self._custody();need(not self.first_error_set,'API_PROBE_FAILED_DURING_SCOPE_CHECK')
    def _event(self,name,value):
        record=self._providers['write_event'](name,value)
        self.events.append(record)
    @serialized_action
    def prepare_once(self):
        try:
            self._guard('BEFORE_PREPARE');need(self.state=='NEW' and not self.prepare_attempted,'API_PROBE_PREPARE_CONSUMED')
            self.prepare_attempted=True;self.state='PREPARING'
            prepared=self._providers['prepare_once'](copy.deepcopy(self._scope),self.budget)
            self.preparation_returned=prepared
            need(type(prepared) is dict and set(prepared)=={'executable','entry','work','lockRows','entryPin','sourceProof'},'API_PROBE_EXACT_PREPARATION')
            need(all(type(prepared[k]) is str and prepared[k] for k in ('executable','entry','work')) and type(prepared['lockRows']) is list and type(prepared['entryPin']) is dict and type(prepared['sourceProof']) is dict,'API_PROBE_PREPARATION_DATA')
            self.preparation=copy.deepcopy(prepared);self._preparation=copy.deepcopy(prepared)
            # Preserve partially initialized lock objects before their initializer.
            Lock=self._components['NativeReadLocks'];self.source_locks=Lock.__new__(Lock)
            Lock.__init__(self.source_locks,self.preparation['lockRows'],guard=lambda:self._guard('SOURCE_LOCK'),progress_guard=self._budget_running)
            self.source_locks.verify();self._guard('AFTER_PREPARE')
            self._event('prepared',dict(scope=self._scope,entryPin=prepared['entryPin'],scientificAcceptance=False))
            self.state='PREPARED';return self.status()
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def start_once(self):
        try:
            self._guard('BEFORE_START');need(self.state=='PREPARED' and not self.start_attempted,'API_PROBE_START_CONSUMED')
            self.start_attempted=True;self.state='START_CONSUMED';self.source_locks.verify()
            self._event('start-consumed',dict(scope=self._scope,entryPin=self.preparation['entryPin'],nativeRetryAuthorized=False))
            self._guard('IMMEDIATELY_BEFORE_NATIVE_SPAWN')
            p=self.preparation
            self.process=self._components['spawn_native'](p['executable'],p['entry'],p['work'])
            Held=self._components['HeldNativeProcess'];self.held=Held.__new__(Held)
            Held.__init__(self.held,self.process);self.native_identity=self.held.capture()
            self._components['verify_after_capture'](self.process)
            self._guard('AFTER_ORIGINAL_NATIVE_CAPTURE');self.state='RUNNING';return self.status()
        except BaseException as error:self._fail(error);raise
    def observe_original(self):
        """Observation of retained originals remains possible on HOLD; no action."""
        try:
            self._custody()
            if self.held is None:return dict(state=self.state,processCaptured=False,newStartAllowed=False)
            return self._providers['observe_original'](self.process,self.held)
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def owned_ui_context(self):
        try:
            self._guard('BEFORE_OWNED_UI_CONTEXT');need(self.state in ('RUNNING','TERMINAL_OBSERVED','RETAINED'),'API_PROBE_UI_CONTEXT_STAGE')
            observed=self.observe_original();need(observed['state']=='ORIGINAL_HANDLE_RUNNING' and observed['identityTrusted'] is True,'API_PROBE_UI_CONTEXT_NOT_ORIGINAL_LIVE')
            result=self._providers['owned_ui_context'](self.preparation,self.process,self.held)
            need(type(result) is dict and result.get('protocol')=='DSG_CAL_API_OWNED_UI_CONTEXT_V1' and result.get('scientificAcceptance') is False,'API_PROBE_UI_CONTEXT_DATA')
            self._guard('AFTER_OWNED_UI_CONTEXT');return result
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def read_probe_once(self):
        try:
            self._guard('BEFORE_PROBE_OBSERVATION');need(self.state=='RUNNING','API_PROBE_NOT_RUNNING')
            observed=self._providers['read_probe'](self.preparation,self.process,self.held)
            # A poll with no receipt has no terminal semantics and consumes no retry.
            if observed is None:return dict(state='WAIT_SAME_ORIGINAL_NATIVE',newStartAllowed=False)
            self.probe_observation=observed
            classified=self._providers['validate_probe'](observed,copy.deepcopy(self._scope))
            need(type(classified) is dict and set(classified)=={'state','outcome','observationPin'} and classified['state'] in ('PROBE_PASSED','CAPABILITY_UNSUPPORTED','PROBE_ERROR','NATIVE_DIAGNOSTIC_ABORT'),'API_PROBE_CLASSIFICATION')
            expected='SUCCESS' if classified['state']=='PROBE_PASSED' else 'ABORT'
            need(classified['outcome']==expected,'API_PROBE_NEGATIVE_CANNOT_BECOME_PASS')
            self.probe_classification=copy.deepcopy(classified);self._guard('AFTER_PROBE_OBSERVATION')
            self._event('probe-observed',dict(classification=classified,scientificAcceptance=False));self.state='TERMINAL_OBSERVED';return copy.deepcopy(classified)
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def retain_once(self):
        try:
            self._guard('BEFORE_RETAIN');need(self.state=='TERMINAL_OBSERVED' and not self.retention_attempted,'API_PROBE_RETAIN_CONSUMED')
            self.retention_attempted=True
            self.retention=self._providers['retain_before_close'](self.preparation,self.probe_observation,self.probe_classification,self.process,self.held)
            need(self._providers['verify_retained'](self.retention) is None,'API_PROBE_RETAIN_VERIFY_OR_THROW')
            self.source_locks.verify();self._guard('AFTER_RETAIN');self.state='RETAINED';return self.status()
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def accept_ui_review(self,raw):
        try:
            self._guard('BEFORE_UI_REVIEW');need(self.state=='RETAINED','API_PROBE_UI_BEFORE_RETENTION')
            need(self._providers['verify_retained'](self.retention) is None,'API_PROBE_RETAIN_VERIFY_OR_THROW')
            observed=self.observe_original();need(observed['state']=='ORIGINAL_HANDLE_RUNNING','API_PROBE_NOT_LIVE_BEFORE_UI_REVIEW')
            self.ui_review=self._providers['validate_ui_review'](raw,self._scope,self.probe_classification,self.process,self.held,self.retention)
            if self.ui_review is None:return dict(state='WAIT_SAME_ORIGINAL_UI_REVIEW',newStartAllowed=False,normalParentZeroEligible=False)
            self._guard('AFTER_UI_REVIEW');self.state='NORMAL_UI_CLOSE_ARMED';return self.status()
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def finalize_after_original_exit(self,ui_close_raw):
        try:
            self._guard('BEFORE_FINALIZATION');need(self.state=='NORMAL_UI_CLOSE_ARMED' and not self.finalization_attempted,'API_PROBE_FINALIZATION_CONSUMED')
            observed=self.observe_original()
            if observed['state']=='ORIGINAL_HANDLE_RUNNING':return dict(state='WAIT_SAME_ORIGINAL_NATIVE_EXIT',newStartAllowed=False)
            need(observed['state']=='ORIGINAL_HANDLE_EXIT_OBSERVED' and observed['exitCode']==0 and observed['identityTrusted'] is True,'API_PROBE_ORIGINAL_ZERO_EXIT_REQUIRED')
            self.finalization_attempted=True
            self.ui_close=self._providers['validate_ui_close'](ui_close_raw,self.ui_review,observed,self._scope,self.process,self.held)
            need(self.ui_close is not None,'API_PROBE_UI_CLOSE_RECORD_REQUIRED')
            need(self._providers['verify_retained'](self.retention) is None,'API_PROBE_RETAIN_VERIFY_OR_THROW')
            self.source_locks.verify();self._guard('BEFORE_POSTEXIT_CONSERVATION')
            self.final_result=self._providers['finalize_after_exit'](self.preparation,self.retention,self.probe_classification,self.ui_review,self.ui_close,observed)
            need(self.final_result is not None,'API_PROBE_FINAL_CONSERVATION_REQUIRED');self.state='CLOSED_RETAINED_LOCKS_HELD';return self.status()
        except BaseException as error:self._fail(error);raise
    @serialized_action
    def release_files_once(self):
        try:
            self._guard('BEFORE_FILE_RELEASE');need(self.state=='CLOSED_RETAINED_LOCKS_HELD' and not self.release_attempted,'API_PROBE_FILE_RELEASE_CONSUMED')
            self.release_attempted=True
            observed=self.observe_original();need(observed['state']=='ORIGINAL_HANDLE_EXIT_OBSERVED' and observed['exitCode']==0 and observed['identityTrusted'] is True,'API_PROBE_EXIT_CHANGED')
            need(self._providers['verify_retained'](self.retention) is None,'API_PROBE_RETAIN_VERIFY_OR_THROW')
            need(self._providers['release_files'](self.retention,self.final_result) is None,'API_PROBE_FILE_RELEASE_VERIFY_OR_THROW')
            need(self.source_locks.release() is None,'API_PROBE_SOURCE_RELEASE_VERIFY_OR_THROW');self.state='COMPLETED_FILES_RELEASED';return self.status()
        except BaseException as error:self._fail(error);raise
    def status(self):
        return dict(state=self.state,firstErrorSet=self.first_error_set,prepareAttempted=self.prepare_attempted,startAttempted=self.start_attempted,
                    originalProcessRetained=self.process is not None,originalHeldIdentityRetained=self.held is not None,
                    probeState=self.probe_classification['state'] if self.probe_classification else None,
                    normalParentZeroEligible=self.state=='COMPLETED_FILES_RELEASED',normalCommonReleasePerformed=False,
                    scientificAcceptance=False,qualifiedControls=0)

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_SOURCE_BOUND_ORIGINAL_PARENT_REQUIRED')
