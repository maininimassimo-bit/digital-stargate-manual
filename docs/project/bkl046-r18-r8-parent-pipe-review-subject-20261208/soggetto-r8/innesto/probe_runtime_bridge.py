"""Lazy original-parent bridge for the existing bounded command dispatcher.

The future verified entry constructs this before reading its original channel.
Factory creation occurs only on prepare, after the real root's R4 BIND_ORIGINAL
confirmation. This avoids racing the physical original binding at module import.
No factory implementation, admission, process/UI action or stream loop is run
by importing these definitions. Models do not qualify the production factory.
"""
import copy,re,threading
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_RUNTIME_'+why)
class OriginalRuntimeBridge:
    def __init__(self,scope,factory):
        need(type(scope) is dict and set(scope)=={'operationRef','sessionNonce','planSha256','implementationSha256'},'SCOPE')
        for k,v in scope.items():need(type(v) is str and re.fullmatch('[a-f0-9]{'+str(32 if k in ('operationRef','sessionNonce') else 64)+'}',v) is not None,'SCOPE_VALUE')
        need(callable(factory.create_once),'ORIGINAL_FACTORY');self.scope=copy.deepcopy(scope);self._scope=copy.deepcopy(scope);self.factory=factory;self._factory=factory;self._create=factory.create_once
        self._actor=threading.current_thread();self.bundle=None;self.session=None;self.providers=None;self._session=None;self._providers=None;self._session_methods=None;self._terminal=None;self._archive_release=None
        self.prepare_attempted=False;self.failed=False;self.first_error=None;self.secondary_errors=[]
    @property
    def state(self):return self.session.state if self.session is not None else ('HOLD' if self.failed else 'AWAIT_ORIGINAL_PREPARATION')
    @property
    def process(self):return self.session.process if self.session is not None else None
    @property
    def held(self):return self.session.held if self.session is not None else None
    def _fail(self,error):
        if not self.failed:self.first_error=error
        elif error is not self.first_error and all(error is not e for e in self.secondary_errors):self.secondary_errors.append(error)
        self.failed=True
        if self.session is not None:
            try:self.session._fail(error)
            except BaseException as secondary:
                if secondary is not self.first_error and all(secondary is not e for e in self.secondary_errors):self.secondary_errors.append(secondary)
    def _custody(self,*,observe=False):
        need(threading.current_thread() is self._actor and self.scope==self._scope and self.factory is self._factory and self.factory.create_once==self._create,'ORIGINAL_RUNTIME_CUSTODY')
        need(observe or not self.failed,'FAILED_NO_NEW_ACTION')
        if self._session is not None:
            need(self.session is self._session and self.providers is self._providers and self.session.scope==self._scope,'ORIGINAL_CREATED_COMPONENTS')
            need(all(getattr(self.session,k)==v for k,v in self._session_methods.items()) and self.providers.supply_terminal_observation==self._terminal and self.providers.archive_release_proof==self._archive_release,'ORIGINAL_CREATED_METHODS')
    def status(self):
        self._custody(observe=True)
        if self.session is not None:return self.session.status()
        return dict(state=self.state,prepareAttempted=self.prepare_attempted,normalParentZeroEligible=False,originalProcessRetained=False,scientificAcceptance=False,qualifiedControls=0)
    def prepare_once(self):
        try:
            self._custody();need(not self.prepare_attempted,'PREPARE_CONSUMED');self.prepare_attempted=True
            self.bundle=self._create(copy.deepcopy(self._scope))
            need(type(self.bundle) is dict and set(self.bundle)=={'session','providers'},'EXACT_FACTORY_BUNDLE')
            self.session=self.bundle['session'];self.providers=self.bundle['providers'];self._session=self.session;self._providers=self.providers
            names=('status','prepare_once','start_once','observe_original','read_probe_once','retain_once','owned_ui_context','accept_ui_review','finalize_after_original_exit','release_files_once')
            need(self.session.scope==self._scope and all(callable(getattr(self.session,k,None)) for k in names) and callable(getattr(self.providers,'supply_terminal_observation',None)) and callable(getattr(self.providers,'archive_release_proof',None)),'ORIGINAL_COMPONENT_INTERFACES')
            self._session_methods={k:getattr(self.session,k) for k in names};self._terminal=self.providers.supply_terminal_observation;self._archive_release=self.providers.archive_release_proof
            return self.session.prepare_once()
        except BaseException as error:self._fail(error);raise
    def _action(self,name,*args,observe=False):
        try:
            self._custody(observe=observe);need(self._session is not None,'PREPARE_REQUIRED')
            return self._session_methods[name](*args)
        except BaseException as error:self._fail(error);raise
    def start_once(self):return self._action('start_once')
    def observe_original(self):
        if self._session is None:return self.status()
        return self._action('observe_original',observe=True)
    def owned_ui_context(self):return self._action('owned_ui_context')
    def read_probe_once(self):return self._action('read_probe_once')
    def retain_once(self):return self._action('retain_once')
    def accept_ui_review(self,raw):return self._action('accept_ui_review',raw)
    def finalize_after_original_exit(self,raw):return self._action('finalize_after_original_exit',raw)
    def release_files_once(self):return self._action('release_files_once')
    def archive_release_proof(self):
        self._custody()
        need(self.state=='COMPLETED_FILES_RELEASED' and self._archive_release is not None,
             'ARCHIVE_PROOF_BEFORE_FORMAL_RELEASE')
        return self._archive_release()

    def supply_terminal_observation(self,raw,process,held):
        try:
            self._custody();need(self._session is not None and process is self._session.process and held is self._session.held,'ORIGINAL_TERMINAL_TARGET')
            return self._terminal(raw,process,held)
        except BaseException as error:self._fail(error);raise

class OriginalStreamLoop:
    """Keep exact original streams/transport and retain on any uncertain IO.

    Retainer must already have its supported nonraising handlers armed before
    entry. The production factory must retain all of its own partial resources.
    No stream is closed or retried by this class; a successful return only follows
    complete session cleanup and an exact flushed final exit response.
    """
    def __init__(self,transport,retainer,stdin,stdout,max_request_bytes):
        need(callable(retainer.raise_if_requested) and callable(retainer.retain_forever),'ORIGINAL_RETAINER')
        need(getattr(retainer,'handlers_armed',None) is True,'NONRAISING_PARENT_HANDLERS_REQUIRED')
        need(type(max_request_bytes) is int and 1<=max_request_bytes<=131072,'REQUEST_BOUND')
        self.transport=transport;self.retainer=retainer;self.stdin=stdin;self.stdout=stdout;self.bound=max_request_bytes
        self._transport=transport;self._retainer=retainer;self._stdin=stdin;self._stdout=stdout;self._actor=threading.current_thread()
        self._dispatch=transport.dispatch;self._failure=transport.channel_failure;self._read=stdin.readline;self._write=stdout.write;self._flush=stdout.flush
        self._retained=retainer.retain_forever;self._interrupted=retainer.raise_if_requested;self.run_attempted=False;self.last_raw=None;self.last_response=None;self.error=None;self.secondary_errors=[]
    def run_once(self):
        need(not self.run_attempted,'STREAM_LOOP_CONSUMED');self.run_attempted=True
        try:
            while True:
                need(threading.current_thread() is self._actor and self.transport is self._transport and self.retainer is self._retainer and self.stdin is self._stdin and self.stdout is self._stdout,'ORIGINAL_CHANNEL_OBJECTS')
                need(self.transport.dispatch==self._dispatch and self.transport.channel_failure==self._failure and self.stdin.readline==self._read and self.stdout.write==self._write and self.stdout.flush==self._flush and self.retainer.retain_forever==self._retained and self.retainer.raise_if_requested==self._interrupted,'ORIGINAL_CHANNEL_METHODS')
                self._interrupted();self.last_raw=self._read(self.bound+1)
                need(type(self.last_raw) is bytes and 0<len(self.last_raw)<=self.bound,'EOF_OR_UNCERTAIN_OR_OVERSIZE_INPUT')
                self.last_response=self._dispatch(self.last_raw);count=self._write(self.last_response)
                need(type(count) is int and count==len(self.last_response),'SHORT_OR_UNCERTAIN_OUTPUT')
                self._flush();self._interrupted()
                if self.transport.exit_authorized:return 0
        except BaseException as error:
            self.error=error
            try:self._failure(error)
            except BaseException as secondary:self.secondary_errors.append(secondary)
            return self._retained(error)

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_VERIFIED_FACTORY_AND_ORIGINAL_CHANNEL_REQUIRED')
