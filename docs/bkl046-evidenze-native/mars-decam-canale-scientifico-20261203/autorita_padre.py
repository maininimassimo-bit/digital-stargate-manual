"""Client used only on the already bound original Python parent's pipes."""
from hashlib import sha256
import json
from os import getpid
from threading import Lock

PROTOCOL='DSG_DECAM_SCIENCE_PARENT_AUTHORITY_V1'
MAX=8192
OPERATION='BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001'


def packed(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')


def unique(rows):
    value=dict(rows)
    if len(value)!=len(rows): raise ValueError('DECAM_CHANNEL_DUPLICATE_KEY')
    return value


class ParentAuthority:
    def __init__(self,source,sink,scope):
        if scope['originalParentPid']!=getpid() or scope['operation']!=OPERATION:
            raise ValueError('DECAM_CHANNEL_ORIGINAL_REQUIRED')
        self._source,self._sink=source,sink
        self._scope=dict(scope)
        self._sequence=0
        self._failed=False
        self._lock=Lock()

    def _exchange(self,verb,body):
        with self._lock:
            if self._failed: raise ValueError('DECAM_CHANNEL_FENCED')
            try:
                self._sequence+=1
                message=dict(protocol=PROTOCOL,sequence=self._sequence,verb=verb,
                             reservation=self._scope['reservation'],body=body)
                raw=packed(message)
                if len(raw)>=MAX: raise ValueError('DECAM_CHANNEL_REQUEST_LIMIT')
                self._sink.write(raw+b'\n'); self._sink.flush()
                line=self._source.readline(MAX+1)
                if not 0<len(line)<=MAX or not line.endswith(b'\n'):
                    raise ValueError('DECAM_CHANNEL_RESPONSE_FRAME')
                answer=json.loads(line,object_pairs_hook=unique)
                expected=dict(protocol=PROTOCOL,sequence=self._sequence,verb=verb,requestSha256=sha256(raw).hexdigest())
                if type(answer) is not dict or set(answer)!=set(expected)|{'result','error'} or any(type(answer[k]) is not type(v) or answer[k]!=v for k,v in expected.items()):
                    raise ValueError('DECAM_CHANNEL_RESPONSE_SCOPE')
                if answer['error'] is not None: raise ValueError(answer['error'])
                return answer['result']
            except BaseException:
                self._failed=True
                raise

    def verify_reviewed_trial(self,descriptor_sha,profile):
        return self._exchange('REVIEW',dict(descriptorSha256=descriptor_sha,profile=profile))

    def issue_start(self,scope,report):
        if scope!=self._scope:
            raise ValueError("DECAM_CHANNEL_START_SCOPE")
        return self._exchange("ISSUE_START",dict(action="START_NATIVE",operation=OPERATION,
            reservation=scope["reservation"],session=scope["session"],slot=221,
            entrySha256=report["startupSha256"],bindingSha256=report["bindingSha256"]))

    def consume_start(self,permit,request):
        return self._exchange("CONSUME_START",dict(permit=permit,request=request))

    def assert_running(self):
        return self._exchange("ASSERT_RUNNING",None)

    def issue_close(self,request):
        return self._exchange("ISSUE_CLOSE",request)

    def consume_close(self,permit,request):
        return self._exchange("CONSUME_CLOSE",dict(permit=permit,request=request))

    def finish(self,proof):
        return self._exchange("OUTCOME",proof)