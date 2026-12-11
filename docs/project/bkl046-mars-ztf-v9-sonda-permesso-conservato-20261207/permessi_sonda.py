"""Route compiled-probe and close evidence through the orientation-only authority."""
from base64 import b64decode,b64encode
from hashlib import sha256

from autorita_delegata import DelegatedAuthority
from conferma import require,wire


def release_request(proof):
    return dict(action="RELEASE_ORIENTATION_PROBE",reservation=proof["reservation"],
        observationSha256=proof["observationSha256"],claimSha256=proof["claimSha256"],
        proofSha256=sha256(wire(proof)).hexdigest())


class ProbeAuthority(DelegatedAuthority):
    def __init__(self, process, configuration, *, read_live, read_prepared, read_close, read_exit, fetch_packet, vault=None, fetch_release_packet=None):
        self._vault=vault
        self._release_packet=None
        self._fetch_release_packet=fetch_release_packet
        self._sources={"preparedStart":read_prepared,"probeClose":read_close,"probeExit":read_exit}
        super().__init__(process,configuration,read_live=read_live,original_window=None,
                         verify_exit=None,fetch_packet=fetch_packet,invocation=None)

    def bind(self):
        return self._rpc("bind")

    def join(self,claim):
        return self._rpc("join",claim)

    def _callback(self,name,args):
        if name=="probeVaultSign" and len(args)==1 and self._vault is not None:
            signature=self._vault(b64decode(args[0],validate=True))
            require(type(signature) is bytes and len(signature)==64,"ZTF_PROBE_AUTH_VAULT")
            return b64encode(signature).decode("ascii")
        if name in self._sources and args==[]:
            return self._sources[name]()
        return super()._callback(name,args)

    def issue(self,request):
        require(self._vault is not None,"ZTF_PROBE_AUTH_VAULT")
        return b64decode(self._rpc("issue",request),validate=True)

    def authorize_close(self,request):
        return self._signed("close",request)

    def authorize_release(self,proof):
        request=release_request(proof)
        fetch_release=self._fetch_release_packet
        packet=self._fetch_packet(request) if fetch_release is None else fetch_release(request,dict(proof))
        require(type(packet) is bytes and 0<len(packet)<=24576,"ZTF_PROBE_AUTH_RELEASE_PACKET")
        result=self._rpc("release",proof,b64encode(packet).decode("ascii"))
        require(self._release_packet is None,"ZTF_PROBE_AUTH_RELEASE_REPLAY")
        self._release_packet=packet
        return result

    def read_release_permit(self):
        require(self._release_packet is not None,"ZTF_PROBE_AUTH_RELEASE_PACKET")
        return self._release_packet

class ProbeControllerClaim:
    """Retain the same verifier while the exact R4 identity is assigned."""
    def __init__(self, process, configuration):
        self._authority=None
        self._claim=None
        self._verifier=ProbeAuthority(process,configuration,read_live=self._read,
            read_prepared=None,read_close=None,read_exit=None,fetch_packet=None)

    def _read(self):
        require(self._authority is not None,"ZTF_ORIENTATION_CONTROLLER_CLAIM_SCOPE")
        return self._authority.read()

    def acquire(self):
        require(self._claim is None,"ZTF_ORIENTATION_CONTROLLER_CLAIM_REPLAY")
        self._claim=self._verifier.acquire()
        return dict(self._claim)

    def bind(self,authority,claim):
        require(self._authority is None and self._claim is not None and claim==self._claim,
                "ZTF_ORIENTATION_CONTROLLER_CLAIM_SCOPE")
        self._authority=authority
        return self._verifier.bind()

    def shutdown(self):
        return self._verifier.shutdown()
