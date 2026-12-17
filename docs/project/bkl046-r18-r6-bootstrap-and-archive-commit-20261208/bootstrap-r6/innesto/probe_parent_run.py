"""Original verified-parent entry candidate; importing performs no operation.

The first bounded frame is status only. Its scope is untrusted binding data,
never admission. The actual factory can create an operation only on a later
prepare after the original root has confirmed ordinary R4 admission and binding.
"""
import copy,json,sys,threading

def need(ok,why):
    if not ok:raise ValueError('API_PROBE_PARENT_ENTRY_'+why)

class ParentRunOwner:
    """Retain original streams, first frame, factory and every partial owner."""
    def __init__(self,factory,retainer,stdin,stdout,*,wire,runtime):
        need(getattr(retainer,'handlers_armed',None) is True,'ARMED_ORIGINAL_RETENTION')
        self.factory=factory;self.retainer=retainer;self.stdin=stdin;self.stdout=stdout
        self.wire=wire;self.runtime=runtime;self.attempted=False;self.bridge=None;self.transport=None;self.loop=None
        self.first_raw=None;self.first_response=None;self.first_error=None;self.secondary_errors=[]
        self._actor=threading.current_thread();self._factory=factory;self._retainer=retainer;self._stdin=stdin;self._stdout=stdout
        self._read=stdin.readline;self._write=stdout.write;self._flush=stdout.flush
        self._retain=retainer.retain_forever;self._interrupt=retainer.raise_if_requested
        self._wire=wire;self._runtime=runtime;self._bridge_class=runtime.OriginalRuntimeBridge
        self._loop_class=runtime.OriginalStreamLoop;self._transport_class=wire.ProbeTransport
        self._pairs=wire.pairs;self._nonfinite=wire.nonfinite;self._bound=wire.MAX_REQUEST_BYTES
    def custody(self):
        need(threading.current_thread() is self._actor and self.factory is self._factory and self.retainer is self._retainer and self.stdin is self._stdin and self.stdout is self._stdout,'ORIGINAL_OWNER_CONTEXT')
        need(self.stdin.readline==self._read and self.stdout.write==self._write and self.stdout.flush==self._flush and self.retainer.retain_forever==self._retain and self.retainer.raise_if_requested==self._interrupt,'ORIGINAL_OWNER_METHODS')
        need(self.wire is self._wire and self.runtime is self._runtime and self.runtime.OriginalRuntimeBridge is self._bridge_class and self.runtime.OriginalStreamLoop is self._loop_class and self.wire.ProbeTransport is self._transport_class and self.wire.pairs is self._pairs and self.wire.nonfinite is self._nonfinite and self.wire.MAX_REQUEST_BYTES==self._bound,'ORIGINAL_PROTOCOL_DEFINITIONS')
    def run_once(self):
        need(not self.attempted,'ENTRY_CONSUMED');self.attempted=True
        try:
            self.custody();self._interrupt();self.first_raw=self._read(self._bound+1)
            raw=self.first_raw
            need(type(raw) is bytes and 0<len(raw)<=self._bound and raw.endswith(b'\n') and raw.count(b'\n')==1 and b'\r' not in raw,'ONE_BOUNDED_FIRST_FRAME')
            request=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=self._pairs,parse_constant=self._nonfinite)
            need(type(request) is dict and set(request)=={'protocol','scope','sequence','command','payload'} and request['protocol']=='DSG_CAL_API_PARENT_COMMAND_V1' and type(request['sequence']) is int and request['sequence']==1 and request['command']=='status' and request['payload'] is None,'INITIAL_STATUS_ONLY')
            self.bridge=self._bridge_class(copy.deepcopy(request['scope']),self.factory)
            self.transport=self._transport_class(self.bridge,self.bridge,
                              confirmation_stream=self.stdin,interrupt=self._interrupt)
            self.first_response=self.transport.dispatch(raw);self.custody()
            written=self._write(self.first_response)
            need(type(written) is int and written==len(self.first_response),'EXACT_INITIAL_RESPONSE_WRITE')
            self._flush();self._interrupt();self.custody()
            self.loop=self._loop_class(self.transport,self.retainer,self.stdin,self.stdout,self._bound)
            result=self.loop.run_once()
            need(type(result) is int and result==0 and self.transport.exit_authorized is True,'EXACT_FINAL_PARENT_ZERO')
            final=self.bridge.status()
            need(final['state']=='COMPLETED_FILES_RELEASED' and final['normalParentZeroEligible'] is True,'ORIGINAL_SESSION_COMPLETED')
            self.custody();return 0
        except BaseException as error:
            self.first_error=error
            if self.transport is not None:
                try:self.transport.channel_failure(error)
                except BaseException as secondary:self.secondary_errors.append(secondary)
            return self._retain(error)

def publish_launch_identity():
    import ctypes
    from ctypes import wintypes
    import os

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    times = [wintypes.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(k.GetCurrentProcess(), *(ctypes.byref(t) for t in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    birth = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    if not birth:
        raise RuntimeError("MISSING_ORIGINAL_CREATION_TIME")
    frame = f"{os.getpid()} {birth}\n".encode("ascii")
    with os.fdopen(3, "wb", buffering=0) as pipe:
        if pipe.write(frame) != len(frame):
            raise RuntimeError("PARTIAL_ORIGINAL_IDENTITY")


def run_parent(bootstrap):
    """Called only by the unchanged source-pinned R6 bootstrap and loader."""
    from tools.scientific_transients import native_verified_bootstrap as canonical
    from tools.scientific_transients import probe_parent_factory,probe_transport,probe_runtime_bridge,parent_handoff
    from pathlib import Path
    need(type(bootstrap) is canonical.BootstrapSession,'EXACT_CANONICAL_R6_BOOTSTRAP')
    bootstrap.assert_intact()
    # Candidate pin for the dedicated plan revision. A different plan needs a new reviewed build.
    plan_digest='9dc03d0d2e574acbf37b0c240baa10adecd3966c4ec87efd613569d91636ed3c'
    plan=Path(bootstrap.loader.root)/'OPERATION-PLAN.txt'
    reader=probe_parent_factory.reader_module()
    raw=reader.secure_read(plan,max_bytes=65536)
    seconds=parent_handoff.read_reviewed_seconds(raw,expected_sha256=plan_digest,expected_bytes=10448)
    bootstrap.assert_intact()
    publish_launch_identity()
    custody,job,anchor,revocation,require_execution=parent_handoff.accept_and_confirm(reviewed_seconds=seconds)
    bootstrap.assert_intact()
    factory=probe_parent_factory.VerifiedProbeFactory(bootstrap,launch_custody=custody,
        launch_claim=(anchor.operation,anchor.reservation,anchor.guardian[0]),job_handle=job,
        execution_anchor=anchor,require_execution=require_execution)
    factory.revocation_handle=revocation
    def diagnostic(event,value):
        raw=(json.dumps(dict(event=event,details=value,scientificAcceptance=False),sort_keys=True,ensure_ascii=True,allow_nan=False)+'\n').encode()
        need(len(raw)<=65536,'BOUNDED_RETAIN_DIAGNOSTIC')
        count=sys.stderr.buffer.write(raw);need(type(count) is int and count==len(raw),'EXACT_DIAGNOSTIC_WRITE');sys.stderr.buffer.flush()
    retainer=factory.primitives.exports['RetentionGuard'](factory,diagnostic)
    retainer.arm_parent_handlers()
    # Raw FileIO.readline never prefetches a later confirmation from the pipe.
    owner=ParentRunOwner(factory,retainer,sys.stdin.buffer.raw,sys.stdout.buffer,wire=probe_transport,runtime=probe_runtime_bridge)
    # Preserve the channel owner as part of the retained factory as well as this
    # stack frame. No resource is adopted, closed or retried on exceptions.
    factory.original_parent_owner=owner
    result=owner.run_once()
    need(type(result) is int and result==0,'NO_RETAIN_RESULT_AS_SUCCESS')
    bootstrap.assert_intact();return 0

if __name__=='__main__':raise RuntimeError('UNCHANGED_R6_BOOTSTRAP_AND_REAL_ORIGINAL_ROOT_REQUIRED')
