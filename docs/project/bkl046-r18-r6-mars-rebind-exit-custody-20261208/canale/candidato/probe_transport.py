"""Bounded data-only dispatcher on the original parent's retained channel.

No socket, PID lookup, path command, evaluator or process creation. A matching
scope is replay protection only; the session's actual admission/ownership/UI
providers remain authoritative. The future parent must retain this object and
its original streams on any exception, unexpected EOF or uncertain response IO.
"""
import copy,json,threading,hmac,os,re,ctypes,msvcrt,sys,time
from ctypes import wintypes
_confirm_hex=os.environ.pop('DSG_BKL051_UI_CONFIRM', '')
_confirm_key=bytes.fromhex(_confirm_hex) if re.fullmatch('[0-9a-f]{64}',_confirm_hex) else None
del _confirm_hex

MAX_REQUEST_BYTES=131072
COMMANDS={'status','prepare','start','observe','ui-context','supply-terminal','read','retain','ui-review','finalize','release','exit'}
TEXT_PAYLOAD={'supply-terminal','ui-review','finalize'}
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_TRANSPORT_'+why)
def pairs(items):
    value={}
    for key,item in items:need(key not in value,'DUPLICATE_KEY');value[key]=item
    return value
def nonfinite(value):raise ValueError('API_PROBE_TRANSPORT_NONFINITE_JSON')
def encode(value):return (json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':'))+'\n').encode()

SELECTOR='LATEST_IMMUTABLE_UI_REVIEW_V1'
READY='DSG_BKL051_UI_REVIEW_READY_V1'


def emit_selection_ready(scope,sequence):
    ordinal=f'{sequence:06d}'
    context='|'.join([READY,*(scope[k] for k in
                      ('operationRef','sessionNonce','planSha256','implementationSha256')),ordinal])
    tag=hmac.digest(_confirm_key,context.encode('ascii'),'sha256').hex()
    message=f'{READY}:{ordinal}:{tag}\n'.encode('ascii')
    stream=sys.stderr.buffer
    need(stream.write(message)==len(message),'SELECTION_READY_SHORT_WRITE')
    stream.flush()


def confirmation_from_pipe(stream,interrupt,budget_guard,scope,sequence):
    """One fixed-size data continuation, read under the original session's budget."""
    prefix=f'{SELECTOR}:{sequence:06d}:'.encode('ascii')
    size=len(prefix)+4+1+64+1+64+1
    need(_confirm_key is not None and stream is not None and callable(interrupt),'CONFIRMATION_CONTEXT')
    fd=stream.fileno()
    handle=msvcrt.get_osfhandle(fd)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    peek=kernel.PeekNamedPipe
    peek.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p,
                   ctypes.POINTER(wintypes.DWORD),ctypes.c_void_p]
    available=wintypes.DWORD()
    ready_sent=False
    while True:
        interrupt()
        budget_guard()
        need(stream.fileno()==fd and msvcrt.get_osfhandle(fd)==handle,'ORIGINAL_CONFIRMATION_STREAM')
        if not peek(handle,None,0,None,ctypes.byref(available),None):
            raise ctypes.WinError(ctypes.get_last_error())
        need(available.value<=size,'UNEXPECTED_CONFIRMATION_BYTES')
        if not ready_sent:
            need(available.value==0,'CONFIRMATION_BEFORE_SELECTION_READY')
            emit_selection_ready(scope,sequence)
            ready_sent=True
        if available.value==size:
            break
        time.sleep(0.05)
    frame=stream.read(size)
    need(type(frame) is bytes and len(frame)==size and frame.startswith(prefix) and
         frame.endswith(b'\n'),'CONFIRMATION_SEQUENCE_OR_FRAME')
    signed,_,tag=frame[:-1].rpartition(b':')
    need(re.fullmatch(prefix+rb'(?:000[1-9]|00[1-5][0-9]|006[0-4]):[0-9a-f]{64}',signed)
         and re.fullmatch(rb'[0-9a-f]{64}',tag),'CONFIRMATION_FIELDS')
    context=b'|'.join([scope[k].encode('ascii') for k in
            ('operationRef','sessionNonce','planSha256','implementationSha256')]+[signed])
    need(hmac.compare_digest(hmac.digest(_confirm_key,context,'sha256').hex().encode(),tag),
         'CONFIRMATION_AUTHENTICITY')
    interrupt()
    budget_guard()
    return signed


class ProbeTransport:
    def __init__(self,session,providers,*,confirmation_stream=None,interrupt=None):
        self.session=session;self.providers=providers;self._session=session;self._providers=providers
        self.scope=copy.deepcopy(session.scope);self._scope=copy.deepcopy(session.scope)
        self._actor=threading.current_thread();self.next_sequence=1;self._busy=False;self.failed=False;self.first_error=None;self.secondary_errors=[];self.exit_authorized=False
        self.requests=[];self.responses=[]
        self._confirmation_stream=confirmation_stream;self._interrupt=interrupt
        self._methods={name:getattr(session,name) for name in ('status','prepare_once','start_once','observe_original','read_probe_once','retain_once','owned_ui_context','accept_ui_review','finalize_after_original_exit','release_files_once')}
        self._terminal=providers.supply_terminal_observation
        self._archive_release=providers.archive_release_proof
    def _fail(self,error):
        if not self.failed:self.first_error=error
        else:self.secondary_errors.append(error)
        self.failed=True
        self.exit_authorized=False
        # A malformed command or uncertain channel write is a supervisor failure,
        # never an instruction to close, release locks, abandon or restart.
        self._session._fail(error)
    def _custody(self):
        need(threading.current_thread() is self._actor and self.session is self._session and self.providers is self._providers and self.scope==self._scope==self._session.scope,'ORIGINAL_CONTEXT')
        need(all(getattr(self._session,k)==v for k,v in self._methods.items()) and self._providers.supply_terminal_observation==self._terminal and self._providers.archive_release_proof==self._archive_release,'ORIGINAL_METHODS')
    def dispatch(self,raw):
        try:
            self._custody();need(not self._busy and not self.exit_authorized,'REENTRANT_OR_EXIT_ALREADY_CONSUMED');self._busy=True
            need(type(raw) is bytes and 0<len(raw)<=MAX_REQUEST_BYTES and raw.endswith(b'\n') and raw.count(b'\n')==1 and b'\r' not in raw,'ONE_BOUNDED_LINE')
            request=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_constant=nonfinite)
            need(type(request) is dict and set(request)=={'protocol','scope','sequence','command','payload'} and request['protocol']=='DSG_CAL_API_PARENT_COMMAND_V1','EXACT_REQUEST')
            need(type(request['sequence']) is int and request['sequence']==self.next_sequence and self.next_sequence<=999999,'SEQUENCE')
            need(type(request['scope']) is dict and request['scope']==self._scope,'SCOPE')
            command=request['command'];need(type(command) is str and command in COMMANDS,'COMMAND')
            if command in TEXT_PAYLOAD:need(type(request['payload']) is str and 0<len(request['payload'].encode('utf-8','strict'))<=65536,'TEXT_PAYLOAD_BOUND')
            else:need(request['payload'] is None,'NO_COMMAND_PAYLOAD')
            need(not self.failed or command in ('status','observe'),'FAILED_CHANNEL_NO_ACTION')
            # Consume before invoking anything that may have uncertain effects.
            self.next_sequence+=1;self.requests.append(raw)
            proof=None
            m=self._methods
            if command=='status':result=m['status']()
            elif command=='prepare':result=m['prepare_once']()
            elif command=='start':result=m['start_once']()
            elif command=='observe':result=m['observe_original']()
            elif command=='ui-context':result=m['owned_ui_context']()
            elif command=='supply-terminal':
                need(self._session.state=='RUNNING','TERMINAL_STAGE')
                self._terminal(request['payload'].encode(),self._session.process,self._session.held);result=m['status']()
            elif command=='read':result=m['read_probe_once']()
            elif command=='retain':result=m['retain_once']()
            elif command=='ui-review':
                need(request['payload']==SELECTOR,'EXACT_BARE_UI_SELECTOR_REQUIRED')
                consumed=False
                def consume(budget_guard):
                    nonlocal consumed
                    self._custody()
                    need(self._busy and not consumed and self.next_sequence==request['sequence']+1,
                         'SAME_PENDING_CONFIRMATION_REQUIRED')
                    consumed=True
                    return confirmation_from_pipe(self._confirmation_stream,self._interrupt,budget_guard,
                                                  self._scope,request['sequence'])
                result=m['accept_ui_review'](consume)
                need(consumed and type(result) is dict and result.get('state')=='NORMAL_UI_CLOSE_ARMED',
                     'UNCERTAIN_UI_SELECTION')
            elif command=='finalize':result=m['finalize_after_original_exit'](request['payload'].encode())
            elif command=='release':result=m['release_files_once']()
            else:
                result=m['status']();need(result['normalParentZeroEligible'] is True and result['state']=='COMPLETED_FILES_RELEASED','FORMAL_COMPLETION_REQUIRED')
                proof=self._archive_release()
                need(type(proof) is dict and proof.get('operation')==self._scope['operationRef'],'ORIGINAL_ARCHIVE_PROOF')
                self.exit_authorized=True
            self._custody();need(not self.failed or command in ('status','observe'),'FAILED_DURING_COMMAND')
            response_fields=dict(protocol='DSG_CAL_API_PARENT_RESPONSE_V1',scope=self._scope,sequence=request['sequence'],command=command,result=result,parentExit0Eligible=self.exit_authorized,scientificAcceptance=False)
            if proof is not None:response_fields['result']=dict(result,archiveProof=proof)
            response=encode(response_fields)
            need(len(response)<=MAX_REQUEST_BYTES,'RESPONSE_BOUND');self.responses.append(response);return response
        except BaseException as error:self._fail(error);raise
        finally:self._busy=False
    def channel_failure(self,error):
        """Original parent calls this for EOF/partial read/write/flush uncertainty."""
        self._fail(error)

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_ORIGINAL_PARENT_STREAMS_REQUIRED')
