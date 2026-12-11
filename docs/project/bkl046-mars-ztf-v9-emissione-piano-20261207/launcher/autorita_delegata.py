"""Bound the scientific parent's requests to the existing signed authority."""
from base64 import b64decode,b64encode
from hashlib import sha256
import json
from queue import Queue, Empty
from threading import Thread
from time import monotonic

from conferma import require, wire

CAP=65536


class DelegatedAuthority:
    def __init__(self, process, configuration, *, read_live, original_window, verify_exit, fetch_packet, invocation, vault_sign=None, plan_sign=None):
        self._process=process
        self._read_live=read_live
        self._window=original_window
        self._verify_exit=verify_exit
        self._fetch_packet=fetch_packet
        self._invocation=invocation
        self._vault_sign=vault_sign
        self._plan_sign=plan_sign
        self._terminal=None
        self._observe=None
        self._prepared=None
        self._sequence=0
        self._failed=False
        self._rpc("configure",configuration)

    def _send(self,value):
        raw=wire(value)+b"\n"
        require(len(raw)<=CAP and self._process.stdin is not None, "ZTF_AUTHORITY_FRAME_SIZE")
        self._process.stdin.write(raw)
        self._process.stdin.flush()

    def _rpc(self,action,*args):
        require(not self._failed,"ZTF_AUTHORITY_FENCED")
        self._sequence+=1
        sequence=self._sequence
        deadline=monotonic()+8
        try:
            self._send(dict(sequence=sequence,action=action,args=args))
            for _ in range(32):
                require(monotonic()<deadline,"ZTF_AUTHORITY_TIMEOUT")
                queue=Queue(maxsize=1)
                Thread(target=lambda:queue.put(self._process.stdout.readline(CAP+1)),daemon=True).start()
                try:
                    row=queue.get(timeout=max(0,deadline-monotonic()))
                except Empty as exc:
                    raise ValueError("ZTF_AUTHORITY_TIMEOUT") from exc
                require(0<len(row)<=CAP and row.endswith(b"\n"),"ZTF_AUTHORITY_REPLY")
                report=json.loads(row)
                require(report["sequence"]==sequence,"ZTF_AUTHORITY_SEQUENCE")
                if "callback" not in report:
                    require(report["ok"] is True,report.get("reason","ZTF_AUTHORITY_REFUSED"))
                    return report["result"]
                result=self._callback(report["callback"],report["args"])
                require(monotonic()<deadline,"ZTF_AUTHORITY_TIMEOUT")
                self._send(dict(sequence=sequence,callbackId=report["callbackId"],ok=True,result=result))
            raise ValueError("ZTF_AUTHORITY_CALLBACK_LIMIT")
        except BaseException:
            self._failed=True
            raise

    def _callback(self,name,args):
        if name=="vaultSignature" and len(args)==1 and self._vault_sign is not None:
            signature=self._vault_sign(b64decode(args[0],validate=True))
            require(type(signature) is bytes and len(signature)==64,"ZTF_AUTHORITY_VAULT_SIGNATURE")
            return b64encode(signature).decode("ascii")
        if name=="planVaultSignature" and len(args)==1 and self._plan_sign is not None:
            signature=self._plan_sign(b64decode(args[0],validate=True))
            require(type(signature) is bytes and len(signature)==64,"ZTF_AUTHORITY_PLAN_SIGNATURE")
            return b64encode(signature).decode("ascii")
        if name=="reservation" and args==[]:
            return self._read_live()
        if name=="preparedStart" and args==[] and self._prepared is not None:
            return self._prepared()
        if name=="originalWindow" and len(args)==1 and self._observe is not None:
            observed=self._window(args[0]["hwnd"])
            require(all(observed[key]==value for key,value in self._observe().items()),
                    "ZTF_AUTHORITY_WINDOW")
            return observed
        if name=="exitProof" and len(args)==1:
            return self._verify_exit(args[0]) is True
        if name=="transcript" and args==[] and self._terminal is not None:
            return self._terminal().decode("ascii")
        if name=="terminalCurrent" and len(args)==2 and self._observe is not None:
            actual=self._read_live()
            return all(actual[key]==args[0][key] for key in ("operation","reservation","session")) and self._observe()==args[1]
        raise ValueError("ZTF_AUTHORITY_CALLBACK")

    def acquire(self):
        return self._rpc("acquire")

    def bind_claim(self,reservation):
        return self._rpc("bindClaim",reservation)

    def join_claim(self,reservation,proof):
        return self._rpc("joinClaim",reservation,proof)

    def bind_prepared_start(self,reader):
        require(self._prepared is None and callable(reader),"ZTF_AUTHORITY_PREPARED_SOURCE")
        self._prepared=reader
        return True

    def bind_terminal_source(self,reader,observe):
        require(self._terminal is None and callable(reader) and callable(observe),"ZTF_AUTHORITY_TERMINAL_SOURCE")
        self._terminal,self._observe=reader,observe
        return True

    def _signed(self,action,request):
        packet=self._fetch_packet(dict(request))
        require(type(packet) is bytes and 0<len(packet)<=24576,"ZTF_AUTHORITY_SIGNER_REPLY")
        return self._rpc(action,request,b64encode(packet).decode("ascii"))

    def authorize_start(self,request):
        return self._signed("start",request)

    def consume_start(self,permission,request):
        return self._rpc("consumeStart",permission,request)

    def _bind_close_transcript(self,request):
        require(self._terminal is not None and self._observe is not None,"ZTF_AUTHORITY_TERMINAL_SOURCE")
        scope={key:request[key] for key in ("operation","reservation","request","session","nonce",
                                            "slot","bindingSha256","descriptorSha256")}
        require(self._rpc("bindTranscript",dict(packetSha256=sha256(self._terminal()).hexdigest(),
                    closeScope=scope,originalProcess=self._observe(),invocation=self._invocation)) is True,
                "ZTF_AUTHORITY_TERMINAL_BIND")
    def authorize_close(self,request):
        self._bind_close_transcript(request)
        return self._signed("close",request)

    def issue(self,request):
        require(self._vault_sign is not None,"ZTF_AUTHORITY_ISSUER_MODE")
        if request["action"]=="CLOSE_NATURAL":
            self._bind_close_transcript(request)
        packet=b64decode(self._rpc("issue",request),validate=True)
        require(0<len(packet)<=2048,"ZTF_AUTHORITY_ISSUER_PACKET")
        return packet

    def issue_plan(self,binding):
        require(self._plan_sign is not None,"ZTF_AUTHORITY_PLAN_MODE")
        packet=b64decode(self._rpc("issuePlan",binding),validate=True)
        require(0<len(packet)<=24576,"ZTF_AUTHORITY_PLAN_PACKET")
        return packet

    def consume_close(self,permission,request):
        return self._rpc("consumeClose",permission,request)

    def authorize_release(self,proof):
        return self._rpc("release",proof)

    def shutdown(self):
        return self._rpc("shutdown")

class ControllerClaim:
    """Hold the same authority session from enrollment consumption through R4 binding."""
    def __init__(self, process, configuration):
        self._live=None
        self._proof=None
        self._authority=DelegatedAuthority(process,configuration,read_live=self._read,
            original_window=None,verify_exit=None,fetch_packet=None,invocation=None)

    def _read(self):
        require(self._live is not None,"ZTF_AUTHORITY_CLAIM_LIVE")
        return self._live()

    def acquire(self):
        require(self._proof is None,"ZTF_AUTHORITY_CLAIM_ACQUIRE_ORDER")
        self._proof=self._authority.acquire()
        return dict(self._proof)

    def bind(self,read_live,proof):
        require(self._live is None and self._proof is not None and proof==self._proof and callable(read_live),
                "ZTF_AUTHORITY_CLAIM_BIND_SCOPE")
        self._live=read_live
        return self._authority.bind_claim(self._read()["reservation"])

    def shutdown(self):
        return self._authority.shutdown()
